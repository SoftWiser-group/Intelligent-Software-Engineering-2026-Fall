using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.RenderGraphModule;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    public sealed class HarborCharacterLineFeature : ScriptableRendererFeature
    {
        CharacterLinePass pass;
        Material vibe, spec;

        public override void Create()
        {
            Dispose(true);
            var shader = Resources.Load<Shader>("HarborArt/CharacterLine");
            if (!shader) return;
            vibe = CreateInk(shader, new Color(.16f, .106f, .17f), 1.35f, .83f, .10f, 0f);
            spec = CreateInk(shader, new Color(.18f, .122f, .13f), 1.38f, .78f, .46f, .26f);
            pass = new CharacterLinePass { renderPassEvent = RenderPassEvent.AfterRenderingSkybox };
        }

        static Material CreateInk(Shader shader, Color ink, float width, float opacity, float pigment, float softLitEdge)
        {
            var material = CoreUtils.CreateEngineMaterial(shader);
            material.SetColor("_HarborInk", ink);
            material.SetVector("_HarborInkShape", new Vector4(width, opacity, pigment, softLitEdge));
            return material;
        }

        public override void AddRenderPasses(ScriptableRenderer renderer, ref RenderingData renderingData)
        {
            var camera = renderingData.cameraData;
            var lines = HarborCharacterLines.For(camera.camera);
            if (pass == null || camera.renderType != CameraRenderType.Base || lines == null ||
                lines.Mode == CharacterLineMode.Off) return;
            pass.Setup(lines, lines.Mode == CharacterLineMode.Vibe ? vibe : spec);
            renderer.EnqueuePass(pass);
        }

        protected override void Dispose(bool disposing)
        {
            CoreUtils.Destroy(vibe);
            CoreUtils.Destroy(spec);
            pass = null;
        }

        sealed class CharacterLinePass : ScriptableRenderPass
        {
            sealed class DrawData
            {
                internal IReadOnlyList<HarborCharacterLines.Surface> sources;
                internal Material ink;
                internal Camera camera;
                internal Plane[] frustum;
            }

            readonly Plane[] frustum = new Plane[6];
            HarborCharacterLines lines;
            Material material;

            internal void Setup(HarborCharacterLines lines, Material material)
            {
                this.lines = lines;
                this.material = material;
            }

            public override void RecordRenderGraph(RenderGraph graph, ContextContainer frameData)
            {
                var resources = frameData.Get<UniversalResourceData>();
                var camera = frameData.Get<UniversalCameraData>().camera;
                using var builder = graph.AddRasterRenderPass<DrawData>("Harbor character lines", out var draw);
                draw.sources = lines.Surfaces;
                draw.ink = material;
                draw.camera = camera;
                draw.frustum = frustum;
                builder.SetRenderAttachment(resources.activeColorTexture, 0, AccessFlags.ReadWrite);
                builder.SetRenderAttachmentDepth(resources.activeDepthTexture, AccessFlags.Read);
                builder.SetRenderFunc(static (DrawData data, RasterGraphContext context) =>
                {
                    GeometryUtility.CalculateFrustumPlanes(data.camera, data.frustum);
                    for (int i = 0; i < data.sources.Count; i++)
                    {
                        var source = data.sources[i];
                        var renderer = source.Renderer;
                        if (!renderer || !renderer.enabled || !renderer.gameObject.activeInHierarchy ||
                            renderer.forceRenderingOff || renderer.shadowCastingMode == ShadowCastingMode.ShadowsOnly ||
                            !GeometryUtility.TestPlanesAABB(data.frustum, renderer.bounds)) continue;
                        var mesh = source.Mesh;
                        if (!mesh) continue;
                        for (int submesh = 0; submesh < mesh.subMeshCount; submesh++)
                            context.cmd.DrawRenderer(renderer, data.ink, submesh, 0);
                    }
                });
            }
        }
    }
}
