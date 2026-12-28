using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    public sealed class HarborWindowLightFeature : ScriptableRendererFeature
    {
        Material material;
        WindowPass pass;

        public override void Create()
        {
            Dispose(true);
            var shader = Resources.Load<Shader>("HarborArt/WindowLight");
            if (!shader) return;
            material = CoreUtils.CreateEngineMaterial(shader);
            pass = new WindowPass(material);
        }

        public override void AddRenderPasses(ScriptableRenderer renderer, ref RenderingData renderingData)
        {
            var data = renderingData.cameraData;
            var light = HarborWindowLight.For(data.camera);
            if (pass != null && data.renderType == CameraRenderType.Base && light &&
                light.Indoors && light.Mode != WindowLightMode.Off && HarborSceneLooks.NightAmount < .995f)
                renderer.EnqueuePass(pass);
        }

        protected override void Dispose(bool disposing)
        {
            CoreUtils.Destroy(material);
            material = null;
            pass = null;
        }

        sealed class WindowPass : ScriptableRenderPass
        {
            static readonly int ViewportToWorld = Shader.PropertyToID("_WindowViewportToWorld");
            static readonly int DepthSize = Shader.PropertyToID("_WindowDepthSize");
            static readonly int Origins = Shader.PropertyToID("_WindowOrigins");
            static readonly int Screen = Shader.PropertyToID("_WindowScreen");
            static readonly int RoomOrigin = Shader.PropertyToID("_WindowRoomOrigin");
            static readonly int RoomMin = Shader.PropertyToID("_WindowRoomMin");
            static readonly int RoomMax = Shader.PropertyToID("_WindowRoomMax");
            static readonly int Aperture = Shader.PropertyToID("_WindowAperture");
            static readonly int Opening = Shader.PropertyToID("_WindowOpening");
            static readonly int Lean = Shader.PropertyToID("_WindowLean");
            static readonly int LightColor = Shader.PropertyToID("_WindowColor");
            static readonly int Power = Shader.PropertyToID("_WindowPower");
            static readonly int BlockerMin = Shader.PropertyToID("_WindowBlockerMin");
            static readonly int BlockerMax = Shader.PropertyToID("_WindowBlockerMax");

            readonly Material material;
            readonly MaterialPropertyBlock block = new();

            sealed class PassData
            {
                internal TextureHandle Color, Depth;
                internal Matrix4x4 Matrix;
                internal Material Material;
                internal MaterialPropertyBlock Properties;
                internal HarborWindowLight Light;
                internal HarborWindowLight.Frame Frame;
                internal Vector4 DepthSize;
                internal int PassIndex;
            }

            internal WindowPass(Material material)
            {
                this.material = material;
                renderPassEvent = RenderPassEvent.BeforeRenderingTransparents;
                ConfigureInput(ScriptableRenderPassInput.Depth);
            }

            public override void RecordRenderGraph(RenderGraph graph, ContextContainer frameData)
            {
                var camera = frameData.Get<UniversalCameraData>().camera;
                var scene = frameData.Get<UniversalResourceData>();
                var light = HarborWindowLight.For(camera);
                if (!light || !scene.activeColorTexture.IsValid() || !scene.cameraDepthTexture.IsValid() ||
                    !light.TryGetFrame(camera, out var frame)) return;

                using var builder = graph.AddRasterRenderPass<PassData>("Harbor cottage window light", out var data);
                data.Color = scene.activeColorTexture;
                data.Depth = scene.cameraDepthTexture;
                data.Matrix = camera.cameraToWorldMatrix * camera.projectionMatrix.inverse;
                data.Material = material;
                data.Properties = block;
                data.Light = light;
                data.Frame = frame;
                var size = graph.GetRenderTargetInfo(data.Depth);
                data.DepthSize = new Vector4(size.width, size.height, 0, 0);
                data.PassIndex = light.Mode == WindowLightMode.Vibe ? 0 : 1;
                builder.UseTexture(data.Depth, AccessFlags.Read);
                builder.SetRenderAttachment(data.Color, 0, AccessFlags.ReadWrite);
                builder.SetRenderFunc(static (PassData p, RasterGraphContext context) =>
                {
                    var props = p.Properties;
                    props.Clear();
                    props.SetMatrix(ViewportToWorld, p.Matrix);
                    props.SetVector(DepthSize, p.DepthSize);
                    props.SetVector(Origins, new Vector4(
                        context.GetTextureUVOrigin(p.Color) == TextureUVOrigin.TopLeft ? 1f : 0f,
                        context.GetTextureUVOrigin(p.Depth) == TextureUVOrigin.TopLeft ? 1f : 0f, 0, 0));
                    props.SetVector(Screen, p.Frame.Screen);
                    props.SetVector(RoomOrigin, p.Light.Origin);
                    props.SetVector(RoomMin, p.Light.RoomMin);
                    props.SetVector(RoomMax, p.Light.RoomMax);
                    props.SetVector(Aperture, p.Frame.Aperture);
                    props.SetVector(Opening, p.Frame.Opening);
                    props.SetVector(Lean, p.Frame.Lean);
                    props.SetVector(LightColor, p.Frame.Color);
                    props.SetVector(Power, p.Frame.Power);
                    props.SetVectorArray(BlockerMin, p.Light.BlockerMin);
                    props.SetVectorArray(BlockerMax, p.Light.BlockerMax);
                    context.cmd.DrawProcedural(Matrix4x4.identity, p.Material, p.PassIndex,
                        MeshTopology.Triangles, 6, 1, props);
                });
            }
        }
    }
}
