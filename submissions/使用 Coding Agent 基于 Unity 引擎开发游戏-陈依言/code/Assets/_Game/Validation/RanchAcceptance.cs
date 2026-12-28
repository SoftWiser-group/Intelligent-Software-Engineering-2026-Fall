using System;
using System.Collections;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        IEnumerator CheckRanch()
        {
            var farm = game.State;
            var yard = game.World.ChickenYard;
            var goods = RanchCatalog.Current.egg;
            Need(Screen.width == 1600 && Screen.height == 900 && farm.day == 28 && !farm.IsRainy,
                "Use the native 1600x900 market morning for the ranch comparison");
            var module = EventSystem.current.GetComponent<StandaloneInputModule>();
            Need(module, "missing ranch input module");
            testPointer = gameObject.AddComponent<HarborStudyPointer>();
            module.inputOverride = testPointer;
            game.World.SetZoom(4.65f);
            game.SelectSceneLook("storybook", false);

            var access = yard.Access + Vector3.right * .68f;
            yield return WalkToRanch(access);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Ranch, "The yard is not reachable from play");
            int originalCoins = farm.coins;
            Need(farm.NestEggs == 0 && !NamedButton("收鸡蛋").interactable, "Fresh nest enabled collection");
            yield return WaitForRanchFraming(yard);
            yield return Picture("Ranch-Sunny");
            yield return ClickVisible("照料小麦");
            Need(farm.HenCaredToday && farm.coins == originalCoins && !NamedButton("照料小麦").interactable,
                "Free grazing or repeat-click gate failed");
            yield return ClickVisible("Close");
            var perch = yard.HenPosition;
            yield return new WaitForSeconds(.94f);
            Need(Vector3.Distance(perch, yard.HenPosition) > .22f, "The hen stayed at the perch after grazing");
            yield return SleepAndCheckMorning();
            Need(farm.IsRainy && farm.NestEggs == 1 && yard.VisibleEggs == 1 && !farm.HenCaredToday,
                "Fed night should leave one rendered egg");

            OpenRanchAt(access);
            yield return WaitForRanchFraming(yard);
            yield return Picture("Ranch-RainReady");
            ProbeRanchCard(yard);
            yield return ClickVisible("照料小麦");
            int paid = RanchCatalog.Current.feedPrice;
            game.CareForHen();
            Need(farm.coins == originalCoins - paid && farm.HenCaredToday && yard.FeedVisible
                && !NamedButton("照料小麦").interactable, "Rain feed charged twice or failed to show in the trough");
            yield return ClickVisible("收鸡蛋");
            game.CollectEggs();
            Need(farm.Item(goods.id).produce == 1 && farm.NestEggs == 0 && yard.VisibleEggs == 0,
                "Collection was repeated or left a rendered egg behind");
            yield return Picture("Ranch-RainCared");
            yield return ClickVisible("Close");
            game.Reload();
            farm = game.State;
            Need(farm.HenCaredToday && farm.Item(goods.id).produce == 1 && farm.coins == originalCoins - paid,
                "Care did not round trip through the farm save");
            yield return SleepAndCheckMorning();
            Need(farm.day == 30 && farm.NestEggs == 1 && !yard.FeedVisible, "Rain feed missed the next egg");

            farm.Item(goods.id).produce = FarmState.StackLimit;
            OpenRanchAt(access);
            Need(!NamedButton("收鸡蛋").interactable, "Full basket is offered collection");
            game.CollectEggs();
            Need(farm.NestEggs == 1 && yard.VisibleEggs == 1, "Full basket lost a nest egg");
            farm.Item(goods.id).produce = 1;
            game.Hud.Open(ScreenPanel.Ranch);
            yield return ClickVisible("收鸡蛋");
            yield return ClickVisible("Close");

            yield return Work(4, GardenTool.Pick);
            Kitchen();
            yield return ClickVisible("烹饪萝卜蒸蛋");
            Need(farm.DishCount("steamed_egg") == 1 && farm.Item(goods.id).produce == 1
                && farm.Item("radish").produce == 0, "The custard consumed the wrong ingredients");
            game.Hud.Close();
            game.Warp(game.World.Shipping + Vector3.back * .94f);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Shipping, "Shipping box reach");
            yield return ClickVisible("放入鸡蛋");
            Need(farm.shipping.Value == goods.sell && farm.Item(goods.id).produce == 0, "Egg shipping price was wrong");
            yield return ClickVisible("撤回鸡蛋");
            game.Hud.Close();
            Trade();
            yield return ClickVisible($"卖出一个{goods.name}    +{goods.sell} 枚");
            Need(farm.coins == originalCoins - paid + goods.sell && farm.Item(goods.id).produce == 0,
                "Selling the recovered egg gave the wrong balance");
            game.Hud.Close();
            yield return SleepAndCheckMorning();
            Need(farm.NestEggs == 0 && farm.DishCount("steamed_egg") == 1, "An unattended night produced an egg or lost food");

            var reserve = FarmState.Create(farm.crops);
            reserve.coins = paid * 4;
            for (int i = 0; i < RanchCatalog.Current.nestCapacity + 1; i++)
            {
                Need(reserve.CareForHen(), "Care was refused because the nest was full");
                reserve.Sleep();
            }
            Need(reserve.NestEggs == RanchCatalog.Current.nestCapacity, "Nest storage overflow");
            if (CaptureRequested("Ranch-Yard"))
            {
                game.enabled = false;
                var eye = game.World.View;
                var from = new Vector3(.61f, .57f, -1f).normalized;
                var lookAt = yard.Access + new Vector3(-1.55f, .58f, .30f);
                eye.transform.SetPositionAndRotation(lookAt + from * 11, Quaternion.LookRotation(-from));
                eye.orthographicSize = 1.42f;
                yield return Picture("Ranch-Yard");
                game.enabled = true;
            }
            Debug.Log($"SPROUT_RANCH_CYCLE days=28,29,30,31 graze=0 feed={paid} eggs=2 custard=1 rawSale={goods.sell} coins={farm.coins} reloaded=true capacity=true missedNight=0");
            if (HarborGame.Flag("-harbor-hen-study")) yield return CheckHenLife();
        }

        IEnumerator WalkToRanch(Vector3 access)
        {
            var start = game.Player.position;
            double deadline = Time.realtimeSinceStartupAsDouble + 5;
            while ((access - new Vector3(game.Player.position.x, 0, game.Player.position.z)).sqrMagnitude > .17f * .17f)
            {
                Need(Time.realtimeSinceStartupAsDouble < deadline,
                    $"The field route to the chicken yard is blocked at {game.Player.position}, aiming for {access}, with {game.Hud.Panel}");
                var direction = Vector3.ProjectOnPlane(access - game.Player.position, Vector3.up).normalized;
                var cameraSpace = game.World.View.transform;
                Vector3 forward = Vector3.ProjectOnPlane(cameraSpace.forward, Vector3.up).normalized;
                Vector3 right = Vector3.ProjectOnPlane(cameraSpace.right, Vector3.up).normalized;
                game.RouteInput = new Vector2(Vector3.Dot(direction, right), Vector3.Dot(direction, forward));
                yield return null;
            }
            game.RouteInput = null;
            Need(Vector3.Distance(start, game.Player.position) > 1, "The ranch approach was not walked");
        }

        void OpenRanchAt(Vector3 access)
        {
            game.Warp(access);
            game.Player.rotation = Quaternion.Euler(0, -75, 0);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Ranch, "The yard interaction did not reopen");
        }

        IEnumerator WaitForRanchFraming(HarborChickenYard yard)
        {
            double deadline = Time.realtimeSinceStartupAsDouble + 2.5;
            while (game.World.View.WorldToViewportPoint(yard.ViewCenter).x < .665f)
            {
                Need(Time.realtimeSinceStartupAsDouble < deadline, "The camera did not frame the ranch beside the card");
                yield return null;
            }
            yield return new WaitForSeconds(.24f);
        }

        void ProbeRanchCard(HarborChickenYard yard)
        {
            Canvas.ForceUpdateCanvases();
            var sheet = GameObject.Find("Ranch sheet").GetComponent<RectTransform>();
            var corners = new Vector3[4];
            sheet.GetWorldCorners(corners);
            var low = RectTransformUtility.WorldToScreenPoint(null, corners[0]);
            var high = RectTransformUtility.WorldToScreenPoint(null, corners[2]);
            bool fits = low.x >= 0 && low.y >= 0 && high.x <= Screen.width && high.y <= Screen.height;
            Need(fits, "The illustrated card fell outside the native window");
            var portrait = game.World.View.WorldToScreenPoint(yard.HenPosition + Vector3.up * .46f);
            bool henCovered = RectTransformUtility.RectangleContainsScreenPoint(sheet, portrait);
            var tray = game.World.View.WorldToScreenPoint(yard.NestCenter);
            bool trayVisible = tray.z > 0 && tray.x > 20 && tray.x < Screen.width-20 &&
                tray.y > 20 && tray.y < Screen.height-20 &&
                !RectTransformUtility.RectangleContainsScreenPoint(sheet,tray);
            int clipped = 0;
            foreach (var label in sheet.GetComponentsInChildren<Text>())
                if (label.preferredWidth > label.rectTransform.rect.width + 1 || label.preferredHeight > label.rectTransform.rect.height + 1)
                    clipped++;
            var care = (RectTransform)NamedButton("照料小麦").transform;
            var collect = (RectTransform)NamedButton("收鸡蛋").transform;
            var close = (RectTransform)NamedButton("Close").transform;
            Debug.Log(FormattableString.Invariant($"SPROUT_RANCH_UI width={high.x-low.x:F0} height={high.y-low.y:F0} care={OutputPixels(care,care.rect.height):F0} collect={OutputPixels(collect,collect.rect.height):F0} close={OutputPixels(close,close.rect.height):F0} clipped={clipped} henCovered={henCovered} trayVisible={trayVisible}"));
            Need(clipped == 0 && !henCovered && trayVisible, "The chicken yard layout obscured its text, the hen or the nest");
        }
    }
}
