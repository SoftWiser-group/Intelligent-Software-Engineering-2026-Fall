using System;
using System.Collections;
using System.Linq;
using UnityEngine;
using UnityEngine.EventSystems;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        IEnumerator CheckWardrobe()
        {
            Need(game.IsMarketSlice && !game.State.IsRainy && game.State.OutfitSelection == FarmerOutfitCatalog.Weather,
                "The wardrobe must open with clear weather and the default outfit");
            var legacy = JsonUtility.FromJson<FarmState>(@"{""version"":1,""day"":29}");
            legacy.Bind(game.State.crops);
            Need(legacy.OutfitSelection == FarmerOutfitCatalog.Weather &&
                FarmerOutfitCatalog.Current.Resolve(legacy.OutfitSelection, legacy.IsRainy).id == "oilskin",
                "The original save version did not follow the weather");

            var module = EventSystem.current.GetComponent<StandaloneInputModule>();
            Need(module, "The wardrobe needs the play input module");
            testPointer = gameObject.AddComponent<HarborStudyPointer>();
            module.inputOverride = testPointer;
            game.SelectTool(GardenTool.Hoe);

            var filters = game.Player.GetComponentsInChildren<MeshFilter>(true);
            var body = filters.Single(item => item.name == "FarmerBody");
            var head = filters.Single(item => item.name == "FarmerHead");
            var dryBody = body.sharedMesh;
            var dryHead = head.sharedMesh;
            var bodyRenderer = body.GetComponent<MeshRenderer>();
            var motor = game.Player.GetComponent<CharacterController>();
            float radius = motor.radius, height = motor.height;
            int renderers = game.Player.GetComponentsInChildren<MeshRenderer>(true).Length;
            Vector3 pivot = body.transform.localPosition;

            yield return OpenWardrobeByPointer();
            yield return ClickVisible("outfit-oilskin");
            Need(game.State.OutfitSelection == "oilskin" && body.sharedMesh != dryBody && head.sharedMesh != dryHead,
                "Choosing the raincoat in clear weather did not update the live farmer");
            var rainBody = body.sharedMesh;
            var rainHead = head.sharedMesh;
            Need(body.GetComponent<MeshRenderer>() == bodyRenderer &&
                game.Player.GetComponentsInChildren<MeshRenderer>(true).Length == renderers &&
                motor.radius == radius && motor.height == height && body.transform.localPosition == pivot,
                "Changing outfit altered the renderer, pivot or motor");

            CheckWardrobeLayout();
            yield return PictureWardrobe("Wardrobe-Front");
            var direction = game.Player.rotation;
            var position = game.Player.position;
            yield return ClickVisible("转身");
            Need(Quaternion.Angle(direction, game.Player.rotation) < 80, "The preview skipped the turn animation");
            for (int frame = 0; frame < 45 && Quaternion.Angle(direction, game.Player.rotation) < 89f; frame++)
                yield return rendered;
            Need(Quaternion.Angle(direction, game.Player.rotation) >= 89f &&
                game.Player.position == position && game.Tool == GardenTool.Hoe, "The preview did not turn in place");
            yield return PictureWardrobe("Wardrobe-Turn");

            // Simulate a different live choice, then read the previous choice on the same clear day.
            Need(game.State.TryChooseOutfit("work"), "Could not prepare a changed in-memory outfit");
            game.State.day = 29;
            game.World.Refresh(game.State);
            game.State.day = 28;
            game.World.Refresh(game.State);
            Need(body.sharedMesh == dryBody && head.sharedMesh == dryHead, "Explicit workwear did not survive a weather change");
            game.Reload();
            Need(!game.World.RainVisible && game.State.OutfitSelection == "oilskin" &&
                body.sharedMesh == rainBody && head.sharedMesh == rainHead, "Same-weather reload left the old clothes equipped");

            yield return OpenWardrobeByPointer();
            yield return ClickVisible("outfit-work");
            yield return ClickVisible("回小屋");
            Need(game.Hud.Panel == ScreenPanel.Home, "The return button did not open the cottage sheet");
            game.Hud.Close();
            yield return SleepAndCheckMorning();
            Need(game.State.day == 29 && game.State.OutfitSelection == "work" &&
                body.sharedMesh == dryBody && head.sharedMesh == dryHead, "Rain overrode the manually chosen workwear");

            yield return OpenWardrobeByPointer();
            yield return ClickVisible("outfit-weather");
            Need(game.State.OutfitSelection == FarmerOutfitCatalog.Weather &&
                body.sharedMesh == rainBody && head.sharedMesh == rainHead, "The weather option did not immediately equip the raincoat");
            game.Reload();
            Need(game.State.OutfitSelection == FarmerOutfitCatalog.Weather && body.sharedMesh == rainBody,
                "The weather option did not survive reload");
            Debug.Log("SPROUT_WARDROBE_CHOICES oldSave=true dryManual=true wetManual=true sameWeatherReload=true weatherRestore=true turn=true");
        }

        IEnumerator PictureWardrobe(string name)
        {
            if (!CaptureRequested(name)) yield break;
            testPointer.position = new Vector2(Screen.width - 12f, Screen.height - 12f);
            for (int frame = 0; frame < 12; frame++) yield return rendered;
            yield return Picture(name);
        }

        IEnumerator OpenWardrobeByPointer()
        {
            game.Hud.Close();
            game.Warp(game.World.Door + Vector3.back * .36f);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Home, "The wardrobe lost the cottage entrance");
            yield return ClickVisible("换衣");
            Need(game.Hud.Panel == ScreenPanel.Wardrobe, "The cottage button did not open the wardrobe");
            game.World.Frame(game.Player.position, snap: true, sideSubject: game.WardrobeCenter,
                sideZoom: HarborGame.WardrobeZoom);
            yield return rendered;
        }

        void CheckWardrobeLayout()
        {
            Need(Screen.width == 1600 && Screen.height == 900, "Use a 1600x900 wardrobe comparison");
            RectTransform first = (RectTransform)NamedButton("outfit-weather").transform;
            var viewport = (RectTransform)first.parent.parent;
            var sheet = (RectTransform)viewport.parent;
            var clip = ScreenRect(viewport);
            int visible = 0;
            float minimumHeight = float.PositiveInfinity;
            foreach (var id in new[] { "weather", "work", "oilskin" })
            {
                var button = NamedButton("outfit-" + id);
                Need(button && button.interactable, "Missing outfit card " + id);
                var area = ScreenRect((RectTransform)button.transform);
                if (area.yMin >= clip.yMin - .5f && area.yMax <= clip.yMax + .5f &&
                    area.xMin >= clip.xMin - .5f && area.xMax <= clip.xMax + .5f) visible++;
                minimumHeight = Mathf.Min(minimumHeight, area.height);
            }

            float avatarLeft = float.PositiveInfinity;
            var camera = game.World.View;
            foreach (var part in game.Player.GetComponentsInChildren<MeshRenderer>())
            {
                if (!part.enabled || !part.name.StartsWith("Farmer", StringComparison.Ordinal)) continue;
                var bounds = part.bounds;
                for (int corner = 0; corner < 8; corner++)
                {
                    var world = new Vector3((corner & 1) == 0 ? bounds.min.x : bounds.max.x,
                        (corner & 2) == 0 ? bounds.min.y : bounds.max.y, (corner & 4) == 0 ? bounds.min.z : bounds.max.z);
                    avatarLeft = Mathf.Min(avatarLeft, camera.WorldToScreenPoint(world).x);
                }
            }
            float gap = avatarLeft - ScreenRect(sheet).xMax;
            Need(visible == 3 && minimumHeight >= 44f && float.IsFinite(gap) && gap > 18f,
                "A wardrobe card was clipped or the sheet covered the preview");
            Debug.Log(FormattableString.Invariant($"SPROUT_WARDROBE_LAYOUT width={ScreenRect(sheet).width:F0} visible={visible} minimumHitHeight={minimumHeight:F0} previewGap={gap:F1}"));
        }

        static Rect ScreenRect(RectTransform rect)
        {
            var corners = new Vector3[4];
            rect.GetWorldCorners(corners);
            var low = RectTransformUtility.WorldToScreenPoint(null, corners[0]);
            var high = RectTransformUtility.WorldToScreenPoint(null, corners[2]);
            return Rect.MinMaxRect(low.x, low.y, high.x, high.y);
        }
    }
}
