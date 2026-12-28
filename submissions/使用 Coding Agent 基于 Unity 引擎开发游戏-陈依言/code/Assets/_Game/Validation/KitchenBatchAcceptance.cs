using System;
using System.Collections;
using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        IEnumerator PreserveBerries(int cell)
        {
            var farm = game.State;
            var berries = farm.Item("strawberry");
            var jam = farm.FindRecipe("strawberry_jam");
            Need(jam != null && jam.sell == 17 && berries.produce == 0 && farm.DishCount(jam.id) == 0,
                "expected a berry recipe and an empty basket after shipping");
            for (int picked = 1; picked <= 4; picked++)
            {
                for (int night = 0; !farm.Ripe(farm.plots[cell]) && night < 2; night++)
                {
                    if (!farm.plots[cell].wet) yield return WaterIfClear(cell);
                    yield return SleepAndCheckMorning();
                }
                Need(farm.Ripe(farm.plots[cell]), "crown did not ripen for the preserves kitchen");
                yield return Work(cell,GardenTool.Pick);
                Need(berries.produce == picked && farm.plots[cell].plantRegrowing,
                    "berries for the pot must be picked from the retained field plant");
            }

            Kitchen();
            int startingFruit = berries.produce;
            int startingJars = farm.DishCount(jam.id);
            int wallet = farm.coins;
            string singleButton = "烹饪" + jam.name;
            string batchButton = "批量烹饪" + jam.name;
            Need(farm.MaxCookable(jam) == 2, "four berries should give two jars");
            int singleClicks = 0;
            for (int i = 0; i < 2; i++)
            {
                yield return ClickVisible(singleButton);
                singleClicks++;
            }
            int singleFruit = berries.produce, singleJars = farm.DishCount(jam.id);
            Need(singleFruit == 0 && singleJars == 2 && farm.coins == wallet, "single-serving control");

            // Replay the same harvested basket for the shortcut. Only the two counts touched
            // by the first cook are rewound; neither branch receives an extra harvested crop.
            berries.produce = startingFruit;
            Array.Find(farm.dishes,d => d.id == jam.id).count = startingJars;
            game.World.ShowCookedDish(false);
            game.Hud.Open(ScreenPanel.Kitchen);
            yield return ScrollIntoView(batchButton);
            var batch = NamedButton(batchButton);
            Need(batch && Array.Exists(batch.GetComponentsInChildren<Text>(),t => t.text == "做 2 份"),
                "batch button must show the actual quantity");
            if (CaptureRequested("29-StrawberryJamBatch"))
            {
                yield return RevealWholeRecipe(batch);
                yield return Picture("29-StrawberryJamBatch");
            }
            yield return ClickVisible(batchButton);
            Need(berries.produce == singleFruit && farm.DishCount(jam.id) == singleJars && farm.coins == wallet
                && !NamedButton(batchButton) && !NamedButton(singleButton).interactable, "batch balance or exhausted recipe controls");
            var serving = game.World.Serving;
            Need(serving && serving.name == "StrawberryJamJar", "the batch selected the wrong serving");
            game.Hud.Close();
            yield return WaitForServing(serving);
            Need(serving.GetComponentInChildren<MeshRenderer>() != null, "cooking did not plate the strawberry jar");
            yield return JarPortrait("30-StrawberryJamJar");

            game.Reload();
            farm = game.State;
            Need(farm.DishCount(jam.id) == 2 && farm.Item("strawberry").produce == 0 && farm.coins == wallet,
                "reloading lost or duplicated the cooked batch");
            game.Hud.Open(ScreenPanel.Bag);
            var bag = GameObject.Find(jam.name);
            Need(bag && Array.Exists(bag.GetComponentsInChildren<Image>(), i => i.sprite && i.sprite.texture.name == jam.id),
                "preserves missing their own basket icon");
            game.Hud.Close();
            Trade();
            string sellButton = "出售" + jam.name;
            yield return ClickVisible(sellButton);
            Need(farm.DishCount(jam.id) == 1 && farm.coins == wallet+17, "sale should pay for only one jar");
            yield return ClickVisible(sellButton);
            Need(!NamedButton(sellButton), "empty jar stock should have no sale action");
            game.Hud.Close();
            game.Reload();
            Need(game.State.DishCount(jam.id) == 0 && game.State.coins == wallet+34, "second jar payment or reload");
            CheckBatchBoundaries();
            yield return ChooseThreeJars();
            Debug.Log($"SPROUT_BERRY_JAM harvested={startingFruit} jars={singleJars} singleClicks={singleClicks} batchClicks=1 sale=17 total=34 saved=true art={serving.name} screen={Screen.width}x{Screen.height}");
        }

        IEnumerator RevealWholeRecipe(Button button)
        {
            var scroll = button.GetComponentInParent<ScrollRect>();
            if (!scroll) yield break;
            var entry = (RectTransform)button.transform.parent;
            var corners = new Vector3[4];
            for (int step = 0; step < 12; step++)
            {
                yield return rendered;
                entry.GetWorldCorners(corners);
                float bottom = scroll.viewport.InverseTransformPoint(corners[0]).y;
                float top = scroll.viewport.InverseTransformPoint(corners[1]).y;
                if (bottom >= scroll.viewport.rect.yMin-1 && top <= scroll.viewport.rect.yMax+1) yield break;
                testPointer.position = RectTransformUtility.WorldToScreenPoint(null,scroll.viewport.TransformPoint(scroll.viewport.rect.center));
                testPointer.Wheel(bottom < scroll.viewport.rect.yMin ? -1 : 1);
                yield return null;
            }
            Need(false, "the batch recipe cost is outside the scroll viewport");
        }

        IEnumerator ChooseThreeJars()
        {
            // These 99 oranges come from the earlier, deliberately prepared basket-capacity case.
            var farm = game.State;
            var jam = farm.FindRecipe("mandarin_jam");
            var oranges = farm.Item("mandarin");
            int startingFruit = oranges.produce, startingJars = farm.DishCount(jam.id);
            int maximum = farm.MaxCookable(jam);
            Need(startingFruit == 99 && maximum == 49, "expected the prepared 99-orange basket");
            Kitchen();

            void CheckSelection(int quantity)
            {
                var panel = GameObject.Find("烹饪份数");
                Need(panel, "quantity picker is absent");
                var labels = panel.GetComponentsInChildren<Text>();
                var selected = Array.Find(labels,l => l.name=="所选烹饪份数");
                var cost = Array.Find(labels,l => l.name=="本次用料-mandarin");
                Need(selected && selected.text.Replace(" ","") == quantity+"份"
                    && cost && cost.text.Replace(" ","") == "×"+(2*quantity), "wrong selected quantity or ingredient cost");
                Need(oranges.produce == startingFruit && farm.DishCount(jam.id) == startingJars, "selection spent ingredients before confirming");
            }

            string open = "批量烹饪" + jam.name;
            yield return ClickVisible(open);
            CheckSelection(2);
            yield return ClickVisible("选择最多份");
            CheckSelection(maximum);
            yield return ClickVisible("取消选择份数");
            Need(!GameObject.Find("烹饪份数") && oranges.produce == startingFruit && farm.DishCount(jam.id) == startingJars,
                "cancelled batch selection changed stock or stayed open");
            yield return ClickVisible(open);
            CheckSelection(2);
            yield return ClickVisible("减少份数");
            CheckSelection(1);
            yield return ClickVisible("增加份数");
            yield return ClickVisible("增加份数");
            CheckSelection(3);
            var confirm = NamedButton("确认烹饪份数");
            Need(confirm && Array.Exists(confirm.GetComponentsInChildren<Text>(),t => t.text.Replace(" ","")=="做3份"),
                "final batch button should show three servings");
            yield return Picture("32-KitchenPortions");
            yield return ClickVisible("确认烹饪份数");
            Need(!GameObject.Find("烹饪份数") && oranges.produce == startingFruit-6 && farm.DishCount(jam.id) == startingJars+3,
                "a chosen batch cooked more than three jars or left the picker open");
            game.Hud.Close();
            game.Reload();
            Need(game.State.Item("mandarin").produce == startingFruit-6 && game.State.DishCount(jam.id) == startingJars+3,
                "chosen three-jar batch did not survive reload");
            Debug.Log($"SPROUT_BATCH_PORTIONS max={maximum} cancelSpent=0 selected=3 used={startingFruit-game.State.Item("mandarin").produce} "
                + $"fruitLeft={game.State.Item("mandarin").produce} added={game.State.DishCount(jam.id)-startingJars} screen={Screen.width}x{Screen.height}");
        }

        void CheckBatchBoundaries()
        {
            FarmState Fixture()
            {
                var state = JsonUtility.FromJson<FarmState>(JsonUtility.ToJson(game.State));
                state.Bind(game.State.crops);
                state.Item("pumpkin").produce = 2;
                state.Item("radish").produce = 1;
                Array.Find(state.dishes,d => d.id == "pumpkin_stew").count = 0;
                return state;
            }

            var repeated = Fixture();
            var stew = repeated.FindRecipe("pumpkin_stew");
            bool first = repeated.Cook(stew,out _);
            bool second = repeated.Cook(stew,out _);
            Need(first && !second && repeated.Item("pumpkin").produce == 1 && repeated.Item("radish").produce == 0
                && repeated.DishCount(stew.id) == 1, "looping two individual cooks should leave one stew");

            var atomic = Fixture();
            Need(atomic.MaxCookable(stew) == 1 && !atomic.Cook(stew,2,out _)
                && atomic.Item("pumpkin").produce == 2 && atomic.Item("radish").produce == 1
                && atomic.DishCount(stew.id) == 0, "a stale two-serving request consumed the first serving");

            var jam = atomic.FindRecipe("strawberry_jam");
            var jarStack = Array.Find(atomic.dishes,d => d.id == jam.id);
            atomic.Item("strawberry").produce = 6;
            jarStack.count = FarmState.StackLimit-1;
            Need(atomic.MaxCookable(jam) == 1 && !atomic.Cook(jam,2,out _)
                && atomic.Item("strawberry").produce == 6 && jarStack.count == FarmState.StackLimit-1,
                "batch overflow should leave the shelf and fruit alone");
            Need(atomic.Cook(jam,1,out _) && atomic.MaxCookable(jam) == 0 && !atomic.Cook(jam,1,out _)
                && jarStack.count == FarmState.StackLimit && atomic.Item("strawberry").produce == 4,
                "a full shelf consumed extra fruit");

            var closed = FarmState.Create(game.State.crops);
            closed.Item("strawberry").produce = 4;
            Need(closed.MaxCookable(jam) == 0 && !closed.Cook(jam,2,out _) && closed.DishCount(jam.id) == 0
                && closed.Item("strawberry").produce == 4, "locked recipe consumed berries");
            Debug.Log("SPROUT_BATCH_ATOMIC requested=2 repeated=1,0,1 atomic=2,1,0 stack=99 locked=true");
        }

        IEnumerator JarPortrait(string name)
        {
            if (!CaptureRequested(name)) yield break;
            var eye = game.World.View;
            var canvas = GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            var farmerPosition = game.Player.position;
            var farmerRotation = game.Player.rotation;
            var oldPosition = eye.transform.position;
            var oldRotation = eye.transform.rotation;
            float oldZoom = eye.orthographicSize;
            bool wasRunning = game.enabled, hadHud = canvas.enabled;
            try
            {
                game.Warp(game.World.Kitchen + new Vector3(-1.85f,0,-.52f));
                game.enabled = false;
                canvas.enabled = false;
                var aim = game.World.Serving.position + Vector3.up * .14f;
                var offset = new Vector3(1.20f,.49f,-1).normalized;
                eye.transform.SetPositionAndRotation(aim+offset*3.2f,Quaternion.LookRotation(-offset));
                eye.orthographicSize = .50f;
                if (name == "30-StrawberryJamJar") JarGlassReadback.Check(game);
                yield return Picture(name);
            }
            finally
            {
                game.Warp(farmerPosition);
                game.Player.rotation = farmerRotation;
                eye.transform.SetPositionAndRotation(oldPosition,oldRotation);
                eye.orthographicSize = oldZoom;
                canvas.enabled = hadHud;
                game.enabled = wasRunning;
            }
        }
    }
}
