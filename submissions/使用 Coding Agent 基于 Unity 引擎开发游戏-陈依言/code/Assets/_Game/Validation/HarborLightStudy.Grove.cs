using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        static readonly GroveMode[] GroveModes = { GroveMode.Original, GroveMode.Vibe, GroveMode.Spec, GroveMode.Sprays };

        IEnumerator RunGroveStudy()
        {
            PrepareStudy();
            HarborLighting.Apply(true);
            game.SelectSceneLook("storybook", false);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.ShelterLight.Select(ShelterLightMode.Spec);
            game.World.ShoreReflection.Select(ShoreReflectionMode.Spec);
            game.SetWorkshopMaterials(true);
            game.SetEdgeStability(EdgeStabilityMode.Spec);
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;
            HarborSceneLooks.SetFarmTime(12.5f * 60f);

            var orchard = game.World.Orchard;
            VerifyGroveGeometry(orchard);
            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            var frames = new StringBuilder("view,mode,changed_rgb6,triangle_count_all_trees\n");
            var gameAngle = new Vector3(6.4f, 12.5f, -15);
            try
            {
                Weather(false);
                game.Warp(new Vector3(.52f, 0, 1.08f));
                FrameSubject(new Vector3(-.12f, 1.02f, 1.88f), gameAngle, 5.85f);
                yield return null;
                CaptureGrove("farm-clear", orchard, target, reader, frames);

                game.Warp(new Vector3(.77f, 0, 6.68f));
                FrameSubject(new Vector3(.52f, 1.60f, 6.86f), new Vector3(.40f, .65f, -1.35f), 3.08f);
                yield return null;
                CaptureGrove("grove-clear", orchard, target, reader, frames);
                VerifyLeafTransmission(target, reader);

                Weather(true);
                game.Warp(new Vector3(.52f, 0, 1.08f));
                FrameSubject(new Vector3(-.12f, 1.02f, 1.88f), gameAngle, 5.85f);
                yield return null;
                CaptureGrove("farm-rain", orchard, target, reader, frames);
            }
            finally
            {
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }
            File.WriteAllText(Path.Combine(path, "grove-frames.csv"), frames.ToString());

            var measuredModes = new[] { GroveMode.Spec, GroveMode.Sprays };
            var measurement = MeasureFrames(measuredModes, orchard.SetGroveMode, blocks: 3, startupFrames: 75);
            while (measurement.MoveNext()) yield return measurement.Current;
        }

        void VerifyLeafTransmission(RenderTexture target, Texture2D reader)
        {
            var orchard = game.World.Orchard;
            orchard.SetGroveMode(GroveMode.Sprays);
            var material = orchard.Trees[orchard.Trees.Count-1].sharedMaterial;
            Require(material.IsKeywordEnabled("HARBOR_THIN_LEAF"), "The thin foliage shader variant was stripped");
            int amount = Shader.PropertyToID("_LeafTransmission");
            float strength = material.GetFloat(amount);
            Quaternion rotation = sun.transform.rotation;
            try
            {
                sun.transform.rotation = Quaternion.LookRotation(new Vector3(.25f,-.39f,-1f));
                material.SetFloat(amount, 0);
                var opaque = ReadFrame(target, reader);
                material.SetFloat(amount, strength);
                var lit = ReadFrame(target, reader);
                material.SetFloat(amount, 0);
                var repeat = ReadFrame(target, reader);
                int litPixels = CountChanged(opaque, lit, 3);
                int repeatPixels = CountChanged(opaque, repeat, 3);
                Require(litPixels > 100 && litPixels > 3 * repeatPixels,
                    $"The painted thickness was not distinguishable in backlight: {litPixels}, repeat={repeatPixels}");
                Debug.Log($"SPROUT_GROVE_TRANSMISSION changed_rgb3={litPixels} repeat_rgb3={repeatPixels}");
            }
            finally
            {
                material.SetFloat(amount, strength);
                sun.transform.rotation = rotation;
            }
        }

        void VerifyGroveGeometry(HarborOrchard orchard)
        {
            orchard.SetGroveMode(GroveMode.Original);
            var renderers = orchard.Trees;
            var meshes = renderers.Select(r => r.GetComponent<MeshFilter>()).ToArray();
            var original = meshes.Select(filter => filter.sharedMesh).ToArray();
            var fruiting = game.State.trees.Select(tree => orchard.RendererFor(tree.id)).ToArray();
            var originalFruit = fruiting.Select(r => r.GetComponent<MeshFilter>().sharedMesh).ToArray();
            var materials = renderers.Select(r => r.sharedMaterial).ToArray();
            int groveTrees = HarborGrove.Shared.Trees.Count;

            foreach (var mode in GroveModes.Skip(1))
            {
                orchard.SetGroveMode(mode);
                int swapped = 0;
                ulong baselineTris = 0, replacementTris = 0;
                for (int i = 0; i < original.Length; i++)
                {
                    var mesh = meshes[i].sharedMesh;
                    if (mesh == original[i]) continue;
                    var material = renderers[i].sharedMaterial;
                    if (mode == GroveMode.Sprays)
                        Require(material.IsKeywordEnabled("HARBOR_BORDER_WIND") && material.IsKeywordEnabled("HARBOR_THIN_LEAF")
                                && mesh.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord0),
                            "A leaf spray lost its wind weights or thin foliage shader");
                    else
                        Require(materials[i] == material, "A previous canopy variant changed its material");
                    Require(mesh.subMeshCount == 1 && renderers[i].gameObject.layer == game.World.ShoreReflection.SourceLayer,
                        $"The grove mesh lost its one material slot or river reflection registration: {mesh.name}");

                    swapped++;
                    baselineTris += original[i].GetIndexCount(0) / 3;
                    replacementTris += mesh.GetIndexCount(0) / 3;
                }
                Require(swapped == groveTrees && replacementTris < baselineTris,
                    $"{mode} did not reduce geometry on all scenery trees: {swapped}/{groveTrees}, {replacementTris}/{baselineTris}");
                for (int i = 0; i < fruiting.Length; i++)
                    Require(originalFruit[i] == fruiting[i].GetComponent<MeshFilter>().sharedMesh,
                        "Switching tree species changed a harvestable canopy or its fruit mesh");
                Debug.Log($"SPROUT_GROVE_GEOMETRY mode={mode} trees={swapped} baseline={baselineTris} variant={replacementTris} fruitTrees={fruiting.Length}");
            }
        }

        void CaptureGrove(string view, HarborOrchard orchard, RenderTexture target,
                          Texture2D reader, StringBuilder frames)
        {
            Color32[] original = null, vibe = null, spec = null;
            foreach (var mode in GroveModes)
            {
                orchard.SetGroveMode(mode);
                game.World.ShoreReflection.Refresh(true);
                var frame = ReadFrame(target, reader, $"{view}-{mode.ToString().ToLowerInvariant()}", useCameraStack: true);
                if (mode == GroveMode.Original) original = frame;
                if (mode == GroveMode.Vibe) vibe = frame;
                if (mode == GroveMode.Spec) spec = frame;
                int changed = CountChanged(frame, original, 6);
                if (mode != GroveMode.Original)
                    Require(changed > 3000, $"The new grove was not visible in {view}/{mode}: {changed}");
                if (mode == GroveMode.Spec)
                    Require(CountChanged(frame, vibe, 6) > 3000, $"The two grove silhouettes looked identical in {view}");
                if (mode == GroveMode.Sprays)
                    Require(CountChanged(frame, spec, 6) > 3000, $"The leaf sprays did not change the visible canopy in {view}");
                long triangles = orchard.Trees.Sum(renderer => (long)renderer.GetComponent<MeshFilter>().sharedMesh.GetIndexCount(0) / 3);
                frames.AppendLine($"{view},{mode},{changed},{triangles}");
                Debug.Log($"SPROUT_GROVE_FRAME view={view} mode={mode} changed={changed} triangles={triangles}");
            }
        }
    }
}
