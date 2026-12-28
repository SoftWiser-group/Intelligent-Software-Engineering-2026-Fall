using System.Collections;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborLightStudy
    {
        IEnumerator RunRiverLandingStudy()
        {
            PrepareStudy();
            HarborLighting.Apply(true);
            HarborSceneLooks.SetLightTreatment(HarborLightTreatment.Spec);
            HarborSceneLooks.SetRelief(true);
            game.World.GroundContact.Select(GroundContactMode.Spec);
            game.World.ShelterLight.Select(ShelterLightMode.Spec);
            game.World.ShoreReflection.Select(ShoreReflectionMode.Spec);
            game.World.MeadowGrass.Select(MeadowGrassMode.Spec);
            game.SetCharacterFinish(CharacterFinishMode.Spec);
            game.SetWorkshopMaterials(true);
            game.SetEdgeStability(EdgeStabilityMode.Spec);
            game.Hud.Close();
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;

            var landing = game.World.RiverLanding;
            var renderers = landing.GetComponentsInChildren<MeshRenderer>();
            Require(renderers.Length == 2 && !landing.GetComponentInChildren<Collider>(),
                "The landing should use one stone and one plant mesh on the existing walkable shore");
            ulong triangles = 0;
            foreach (var renderer in renderers)
            {
                var mesh = renderer.GetComponent<MeshFilter>().sharedMesh;
                Require(mesh.subMeshCount == 1 && renderer.gameObject.layer == game.World.ShoreReflection.SourceLayer,
                    "The landing mesh lost its material or river reflection");
                triangles += mesh.GetIndexCount(0) / 3;
            }
            Require(triangles <= 6500, "The river landing exceeded its geometry budget");
            Debug.Log($"SPROUT_LANDING_GEOMETRY renderers={renderers.Length} triangles={triangles}");

            var target = RenderTexture.GetTemporary(Screen.width, Screen.height, 24,
                RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width, target.height, TextureFormat.RGBA32, false);
            var gameAngle = new Vector3(6.4f, 12.5f, -15f);
            var riverAngle = new Vector3(.54f, .88f, -1.32f);

            try
            {
                Weather(false);
                game.SelectSceneLook("storybook", false);
                HarborSceneLooks.SetFarmTime(12.5f * 60f);
                game.Warp(new Vector3(6.04f, 0, -.78f));
                game.Player.rotation = Quaternion.Euler(0, 89f, 0);
                FrameSubject(new Vector3(1.25f, .70f, .62f), gameAngle, 5.55f);
                yield return null;
                CompareRiverLanding("farm", target, reader);

                game.SelectSceneLook("wuthering", false);
                FrameSubject(new Vector3(6.51f, .70f, -.88f), riverAngle, 3.50f);
                yield return null;
                CompareRiverLanding("shore", target, reader);

                Weather(true);
                yield return null;
                CompareRiverLanding("rain", target, reader);

                Weather(false);
                HarborSceneLooks.SetFarmTime(21f * 60f);
                yield return null;
                CompareRiverLanding("night", target, reader);
            }
            finally
            {
                landing.gameObject.SetActive(true);
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }

            HarborSceneLooks.SetFarmTime(12.5f * 60f);
            var measurement = MeasureFrames(new[] { false, true }, landing.gameObject.SetActive, blocks: 2, startupFrames: 64);
            while (measurement.MoveNext()) yield return measurement.Current;
            landing.gameObject.SetActive(true);
        }

        void CompareRiverLanding(string shot, RenderTexture target, Texture2D reader)
        {
            var landing = game.World.RiverLanding.gameObject;
            var reflection = game.World.ShoreReflection;
            landing.SetActive(false);
            reflection.Refresh(true);
            var before = ReadFrame(target, reader, shot + "-before", useCameraStack: true);
            landing.SetActive(true);
            reflection.Refresh(true);
            var after = ReadFrame(target, reader, shot + "-after", useCameraStack: true);
            int changed = CountChanged(before, after, 6);
            Require(changed > 4000, $"The new river landing has no clear coverage in {shot}: {changed}");
            Debug.Log($"SPROUT_LANDING_FRAME view={shot} changed_rgb6={changed}");
        }
    }
}
