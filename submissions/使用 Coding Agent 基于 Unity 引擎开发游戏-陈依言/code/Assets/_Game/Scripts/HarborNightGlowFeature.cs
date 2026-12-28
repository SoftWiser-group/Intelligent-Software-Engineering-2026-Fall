using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Experimental.Rendering;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    public sealed class HarborNightGlowFeature : ScriptableRendererFeature
    {
        Material material;
        GlowPass pass;

        public override void Create()
        {
            Dispose(true);
            var shader = Resources.Load<Shader>("HarborArt/GlowSpec");
            if (!shader) return;
            material = CoreUtils.CreateEngineMaterial(shader);
            pass = new GlowPass(material);
        }

        public override void AddRenderPasses(ScriptableRenderer renderer, ref RenderingData renderingData)
        {
            var camera = renderingData.cameraData;
            if (pass == null || camera.renderType != CameraRenderType.Base) return;
            var glow = HarborNightGlow.For(camera.camera);
            if (!glow || !glow.EmissionActive || glow.Sources.Count == 0) return;
            renderer.EnqueuePass(pass);
        }

        protected override void Dispose(bool disposing)
        {
            CoreUtils.Destroy(material);
            material = null;
            pass = null;
        }

        sealed class GlowPass : ScriptableRenderPass
        {
            static readonly int InputTexture = Shader.PropertyToID("_HarborGlowInput");
            static readonly int DetailTexture = Shader.PropertyToID("_HarborGlowDetail");
            static readonly int SampleStep = Shader.PropertyToID("_HarborGlowStep");
            static readonly int Parameters = Shader.PropertyToID("_HarborGlowParameters");

            readonly Material material;
            readonly GraphicsFormat glowFormat;
            readonly MaterialPropertyBlock properties = new();
            readonly Plane[] frustum = new Plane[6];
            readonly List<HarborNightGlow.Source> visibleSources = new();

            sealed class MaskData
            {
                internal List<HarborNightGlow.Source> Sources;
                internal int MaterialPass;
            }

            sealed class FilterData
            {
                internal TextureHandle Input, Detail, Target;
                internal Material Material;
                internal MaterialPropertyBlock Properties;
                internal Vector2 Step;
                internal float Strength;
                internal int Pass;
            }

            internal GlowPass(Material material)
            {
                this.material = material;
                const GraphicsFormat packed = GraphicsFormat.B10G11R11_UFloatPack32;
                glowFormat = SystemInfo.IsFormatSupported(packed, GraphicsFormatUsage.Render | GraphicsFormatUsage.Linear)
                    ? packed : GraphicsFormat.R16G16B16A16_SFloat;
                renderPassEvent = RenderPassEvent.BeforeRenderingPostProcessing;
            }

            public override void RecordRenderGraph(RenderGraph graph, ContextContainer frameData)
            {
                var scene = frameData.Get<UniversalResourceData>();
                var camera = frameData.Get<UniversalCameraData>().camera;
                var glow = HarborNightGlow.For(camera);
                if (!glow || !scene.activeDepthTexture.IsValid() || !scene.activeColorTexture.IsValid()) return;
                float strength = Mathf.Clamp01(glow.SelectiveStrength);

                var depth = graph.GetRenderTargetInfo(scene.activeDepthTexture);
                // The full-size mask shares the active depth attachment and must use its sample count.
                if (depth.msaaSamples != 1 || depth.volumeDepth != 1) return;

                GeometryUtility.CalculateFrustumPlanes(camera, frustum);
                visibleSources.Clear();
                var sources = glow.Sources;
                for (int i = 0; i < sources.Count; i++)
                {
                    var source = sources[i];
                    var renderer = source.Renderer;
                    if (!renderer || !source.Material || !renderer.enabled ||
                        !renderer.gameObject.activeInHierarchy || renderer.forceRenderingOff ||
                        renderer.shadowCastingMode == ShadowCastingMode.ShadowsOnly ||
                        (camera.cullingMask & (1 << renderer.gameObject.layer)) == 0 ||
                        !GeometryUtility.TestPlanesAABB(frustum, renderer.bounds)) continue;
                    visibleSources.Add(source);
                }
                if (visibleSources.Count == 0) return;

                AddSources(graph, "Harbor glass HDR", scene.activeColorTexture, scene.activeDepthTexture,
                    shaderPass: 1, blend: true);
                if (strength <= 0f) return;

                var mask = CreateTexture(graph, depth.width, depth.height, "Harbor glow source mask", true);
                AddSources(graph, "Harbor glow source mask", mask, scene.activeDepthTexture,
                    shaderPass: 0, blend: false);

                int width = (depth.width + 3) / 4;
                int height = (depth.height + 3) / 4;
                var quarter = CreateTexture(graph, width, height, "Harbor glow quarter mask");
                var horizontal = CreateTexture(graph, width, height, "Harbor glow horizontal");
                var blurred = CreateTexture(graph, width, height, "Harbor glow blurred");

                AddFilter(graph, "Harbor glow downsample", 0, mask, quarter,
                    new Vector2(1f / depth.width, 1f / depth.height));
                AddFilter(graph, "Harbor glow horizontal blur", 1, quarter, horizontal,
                    new Vector2(1f / width, 0f));
                AddFilter(graph, "Harbor glow vertical blur", 1, horizontal, blurred,
                    new Vector2(0f, 1f / height));
                AddFilter(graph, "Harbor glow composite", 2, blurred, scene.activeColorTexture,
                    Vector2.zero, quarter, strength);
            }

            void AddSources(RenderGraph graph, string name, TextureHandle color, TextureHandle depth,
                int shaderPass, bool blend)
            {
                using var builder = graph.AddRasterRenderPass<MaskData>(name, out var data);
                data.Sources = visibleSources;
                data.MaterialPass = shaderPass;
                builder.SetRenderAttachment(color, 0, blend ? AccessFlags.ReadWrite : AccessFlags.Write);
                builder.SetRenderAttachmentDepth(depth, AccessFlags.Read);
                builder.SetRenderFunc(static (MaskData draw, RasterGraphContext context) =>
                {
                    foreach (var source in draw.Sources)
                        context.cmd.DrawRenderer(source.Renderer, source.Material, source.Submesh, draw.MaterialPass);
                });
            }

            TextureHandle CreateTexture(RenderGraph graph, int width, int height, string name, bool clear = false)
            {
                return graph.CreateTexture(new TextureDesc(width, height)
                {
                    name = name,
                    format = glowFormat,
                    msaaSamples = MSAASamples.None,
                    filterMode = FilterMode.Bilinear,
                    wrapMode = TextureWrapMode.Clamp,
                    clearBuffer = clear,
                    clearColor = Color.clear
                });
            }

            void AddFilter(RenderGraph graph, string name, int passIndex, TextureHandle input, TextureHandle target,
                Vector2 step, TextureHandle detail = default, float strength = 0f)
            {
                using var builder = graph.AddRasterRenderPass<FilterData>(name, out var data);
                data.Input = input;
                data.Detail = detail;
                data.Target = target;
                data.Material = material;
                data.Properties = properties;
                data.Step = step;
                data.Strength = strength;
                data.Pass = passIndex;
                builder.UseTexture(input, AccessFlags.Read);
                if (detail.IsValid()) builder.UseTexture(detail, AccessFlags.Read);
                builder.SetRenderAttachment(target, 0, detail.IsValid() ? AccessFlags.ReadWrite : AccessFlags.WriteAll);
                builder.SetRenderFunc(static (FilterData filter, RasterGraphContext context) =>
                {
                    var props = filter.Properties;
                    props.Clear();
                    RTHandle inputTexture = filter.Input;
                    props.SetTexture(InputTexture, inputTexture.rt);
                    var targetOrigin = context.GetTextureUVOrigin(filter.Target);
                    bool flip = context.GetTextureUVOrigin(filter.Input) != targetOrigin;
                    bool flipDetail = false;
                    if (filter.Detail.IsValid())
                    {
                        RTHandle detailTexture = filter.Detail;
                        props.SetTexture(DetailTexture, detailTexture.rt);
                        flipDetail = context.GetTextureUVOrigin(filter.Detail) != targetOrigin;
                    }
                    props.SetVector(SampleStep, new Vector4(filter.Step.x, filter.Step.y, 0f, 0f));
                    props.SetVector(Parameters, new Vector4(flip ? 1f : 0f, flipDetail ? 1f : 0f, filter.Strength, 0f));
                    context.cmd.DrawProcedural(Matrix4x4.identity, filter.Material, filter.Pass, MeshTopology.Triangles,
                        3, 1, props);
                });
            }
        }
    }
}
