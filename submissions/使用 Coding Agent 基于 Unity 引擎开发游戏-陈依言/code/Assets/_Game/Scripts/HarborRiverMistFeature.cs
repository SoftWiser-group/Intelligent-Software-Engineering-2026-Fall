using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    public sealed class HarborRiverMistFeature : ScriptableRendererFeature
    {
        Material material;
        MistPass pass;

        public override void Create()
        {
            Dispose(true);
            var shader = Resources.Load<Shader>("HarborArt/RiverMist");
            if (!shader) return;
            material = CoreUtils.CreateEngineMaterial(shader);
            pass = new MistPass(material);
        }

        public override void AddRenderPasses(ScriptableRenderer renderer, ref RenderingData renderingData)
        {
            var camera = renderingData.cameraData;
            var mist = HarborRiverMist.For(camera.camera);
            if (pass == null || camera.renderType != CameraRenderType.Base ||
                mist == null || mist.Mode == RiverMistMode.Off) return;
            renderer.EnqueuePass(pass);
        }

        protected override void Dispose(bool disposing)
        {
            CoreUtils.Destroy(material);
            pass = null;
        }

        sealed class MistPass : ScriptableRenderPass
        {
            static readonly int Frustum = Shader.PropertyToID("_HarborMistViewportToWorld");
            static readonly int TextureOrigins = Shader.PropertyToID("_HarborMistOrigins");
            static readonly int GridSize = Shader.PropertyToID("_HarborMistGrid");
            static readonly int FogTexture = Shader.PropertyToID("_HarborMistTexture");
            static readonly int FogAir = Shader.PropertyToID("_HarborMistAir");
            static readonly int FogLighting = Shader.PropertyToID("_HarborMistLighting");
            static readonly int FogCount = Shader.PropertyToID("_HarborMistCount");
            static readonly int FogMin = Shader.PropertyToID("_HarborMistMin");
            static readonly int FogMax = Shader.PropertyToID("_HarborMistMax");
            static readonly int FogShape = Shader.PropertyToID("_HarborMistShape");
            static readonly int IgnoreShadow = Shader.PropertyToID("_HarborMistIgnoreShadow");

            readonly Material material;
            readonly MaterialPropertyBlock block = new();

            sealed class PassData
            {
                internal TextureHandle Depth, Scattering, Target;
                internal Matrix4x4 ViewportToWorld;
                internal Vector4 Grid;
                internal Material Material;
                internal MaterialPropertyBlock Block;
                internal HarborRiverMist Mist;
                internal int Index;
                internal bool IgnoreShadows;
            }

            internal MistPass(Material material)
            {
                this.material = material;
                renderPassEvent = RenderPassEvent.BeforeRenderingTransparents;
                ConfigureInput(ScriptableRenderPassInput.Depth);
            }

            public override void RecordRenderGraph(RenderGraph graph, ContextContainer frameData)
            {
                var scene = frameData.Get<UniversalResourceData>();
                var camera = frameData.Get<UniversalCameraData>().camera;
                var mist = HarborRiverMist.For(camera);
                if (mist == null || !scene.activeColorTexture.IsValid() || !scene.cameraDepthTexture.IsValid()) return;

                var size = graph.GetRenderTargetInfo(scene.activeColorTexture);
                var viewportToWorld = camera.cameraToWorldMatrix * camera.projectionMatrix.inverse;
                if (mist.IntegratesAtQuarterSize)
                {
                    int width = (size.width + 3) / 4, height = (size.height + 3) / 4;
                    var desc = new TextureDesc(width, height)
                    {
                        name = "Harbor river mist integration",
                        format = GraphicsFormat.R16G16B16A16_SFloat,
                        filterMode = FilterMode.Point,
                        wrapMode = TextureWrapMode.Clamp
                    };
                    var fog = graph.CreateTexture(desc);
                    var grid = new Vector4(width, height, size.width, size.height);
                    mist.LastGrid = new Vector2Int(width, height);
                    AddPass(graph, scene, mist, viewportToWorld, grid, fog, 2);
                    AddPass(graph, scene, mist, viewportToWorld, grid, fog, 3);
                }
                else
                {
                    mist.LastGrid = new Vector2Int(size.width, size.height);
                    AddPass(graph, scene, mist, viewportToWorld, new Vector4(0, 0, size.width, size.height),
                        TextureHandle.nullHandle, mist.Mode == RiverMistMode.Spec ? 1 : 0);
                }
            }

            void AddPass(RenderGraph graph, UniversalResourceData scene, HarborRiverMist mist, Matrix4x4 viewportToWorld,
                         Vector4 grid, TextureHandle scattering, int index)
            {
                bool integrate = index == 2;
                using var builder = graph.AddRasterRenderPass<PassData>(
                    integrate ? "Harbor mist integration" : "Harbor mist composite", out var data);
                data.Depth = scene.cameraDepthTexture;
                data.Scattering = scattering;
                data.Target = integrate ? scattering : scene.activeColorTexture;
                data.ViewportToWorld = viewportToWorld;
                data.Grid = grid;
                data.Material = material;
                data.Block = block;
                data.Mist = mist;
                data.Index = index;
                data.IgnoreShadows = mist.IgnoreSunShadows;
                builder.UseTexture(data.Depth, AccessFlags.Read);
                if (scene.mainShadowsTexture.IsValid()) builder.UseTexture(scene.mainShadowsTexture, AccessFlags.Read);
                if (index == 3) builder.UseTexture(scattering, AccessFlags.Read);

                builder.SetRenderAttachment(data.Target, 0, integrate ? AccessFlags.WriteAll : AccessFlags.ReadWrite);
                builder.SetRenderFunc(static (PassData p, RasterGraphContext context) =>
                {
                    var props = p.Block;
                    props.Clear();
                    props.SetMatrix(Frustum, p.ViewportToWorld);
                    props.SetVector(GridSize, p.Grid);
                    props.SetVector(TextureOrigins, new Vector4(
                        context.GetTextureUVOrigin(p.Target) == TextureUVOrigin.TopLeft ? 1f : 0f,
                        context.GetTextureUVOrigin(p.Depth) == TextureUVOrigin.TopLeft ? 1f : 0f,
                        p.Index == 3 && context.GetTextureUVOrigin(p.Scattering) == TextureUVOrigin.TopLeft ? 1f : 0f, 0));
                    props.SetVector(FogAir, p.Mist.Air);
                    props.SetVector(FogLighting, p.Mist.Lighting);
                    props.SetFloat(FogCount, p.Mist.Count);
                    props.SetVectorArray(FogMin, p.Mist.Minimum);
                    props.SetVectorArray(FogMax, p.Mist.Maximum);
                    props.SetVectorArray(FogShape, p.Mist.Shape);
                    props.SetFloat(IgnoreShadow, p.IgnoreShadows ? 1f : 0f);
                    if (p.Index == 3)
                    {
                        RTHandle texture = p.Scattering;
                        props.SetTexture(FogTexture, texture.rt);
                    }
                    context.cmd.DrawProcedural(Matrix4x4.identity, p.Material, p.Index,
                        MeshTopology.Triangles, 3, 1, props);
                });
            }
        }
    }
}
