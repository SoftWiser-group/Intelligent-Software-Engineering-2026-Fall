using System;
using System.Collections;
using System.Linq;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UI;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        void AtShippingChest()
        {
            game.Warp(game.World.Shipping + Vector3.back * .76f);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Shipping,"shipping chest could not be opened");
        }

        IEnumerator MixedDispatch()
        {
            var farm = game.State;
            // The earlier full-basket test deliberately left one orange on the south tree.
            // A partially picked tree keeps that fruit until the player clears its crown.
            Need(farm.Remaining("south-bank")==1 && farm.Remaining("west-lawn")==3,"unexpected orchard after the capped harvest");
            yield return Gather("south-bank");
            Need(farm.Remaining("south-bank")==0 && farm.NightsUntilRipe("south-bank")==3,"last orange did not start regrowth");
            Trade();
            Press("卖出一个蜜橘");
            game.Hud.Close();
            for (int night = 0; night < 3; night++) yield return SleepAndCheckMorning();
            game.Reload();
            farm = game.State;
            Need(farm.Remaining("south-bank")==3 && farm.Remaining("west-lawn")==3,"both trees should now carry a fresh full crop");
            int fruitBefore = farm.ShippingStock("mandarin");
            int jarsBefore = farm.ShippingStock("mandarin_jam");
            int wallet = farm.coins;
            Need(farm.shipping.Value == 0 && !game.World.ShippingSignalRaised,"empty chest signal at start");
            Need(fruitBefore <= FarmState.StackLimit-6,"both trees must fit in basket");
            yield return Gather("west-lawn");
            yield return Gather("south-bank");
            Need(farm.ShippingStock("mandarin") == fruitBefore+6,"expected six freshly picked oranges");
            Kitchen();
            yield return ClickVisible("批量烹饪蜜橘果酱");
            yield return ClickVisible("确认烹饪份数");
            Need(farm.ShippingStock("mandarin_jam") == jarsBefore+2 && farm.ShippingStock("mandarin") == fruitBefore+2,
                "failed to cook two preserves for consignment");
            game.Hud.Close();
            yield return DispatchFlagPicture("35-DispatchFlagDown");

            AtShippingChest();
            yield return ClickVisible("放入蜜橘果酱");
            Need(game.World.ShippingSignalRaised && farm.shipping.Value == 13 && farm.coins == wallet,
                "first deposit did not raise the flag or paid before dawn");
            yield return ClickVisible("撤回蜜橘果酱");
            Need(!game.World.ShippingSignalRaised && farm.shipping.Value == 0
                && farm.ShippingStock("mandarin_jam") == jarsBefore+2,"last withdrawal should lower the flag and restore the jar");
            yield return ClickVisible("放入蜜橘");
            yield return ClickVisible("放入蜜橘果酱");
            yield return ClickVisible("放入蜜橘果酱");
            Need(game.World.ShippingSignalRaised && farm.shipping.Value == 31 && farm.coins == wallet,
                "expected two jars and one fruit payable tomorrow");
            game.Hud.Close();
            game.Reload();
            farm = game.State;
            Need(game.World.ShippingSignalRaised && farm.shipping.Count("mandarin_jam")==2 && farm.shipping.Count("mandarin")==1
                && farm.ShippingStock("mandarin_jam") == jarsBefore && farm.ShippingStock("mandarin") == fruitBefore+1
                && farm.coins == wallet,"mixed crate or inventory did not survive reload");
            yield return DispatchFlagPicture("36-DispatchFlagUp");
            AtShippingChest();
            var estimate = GameObject.Find("预计到账");
            Need(estimate && estimate.GetComponent<Text>().text=="31 枚","visible crate estimate disagrees with its deposits");
            yield return Picture("33-ShippingMixed");
            game.Hud.Close();

            int arrival = farm.day + 1;
            yield return SleepAndCheckMorning();
            Need(game.Hud.Panel==ScreenPanel.None,"a shipping payment interrupted the morning with a popup");
            game.Reload();
            farm = game.State;
            var receipt = farm.shipping.LastReceipt;
            Need(farm.day == arrival && farm.coins == wallet+31 && farm.shipping.Value == 0 && !game.World.ShippingSignalRaised
                && receipt != null && receipt.day == arrival && receipt.total == 31 && receipt.lines.Count == 2,
                "overnight settlement, reload or receipt total was incorrect");
            string booked = JsonUtility.ToJson(receipt);
            game.Warp(game.World.Door + Vector3.back*.36f);
            Need(game.Interact() && game.Hud.Panel==ScreenPanel.Home,"home receipt entry unreachable");
            yield return ClickVisible("查看出货单");
            CheckDispatchSheet(arrival);
            yield return Picture("34-ShippingReceipt");
            yield return ClickVisible("返回农舍");
            Need(game.Hud.Panel==ScreenPanel.Home,"home receipt returned to wrong panel");
            game.Hud.Close();

            AtShippingChest();
            yield return ClickVisible("查看出货单");
            CheckDispatchSheet(arrival);
            yield return ClickVisible("返回出货箱");
            Need(game.Hud.Panel==ScreenPanel.Shipping,"chest receipt returned to wrong panel");
            game.Hud.Close();
            yield return SleepAndCheckMorning();
            game.Reload();
            farm = game.State;
            Need(farm.coins == wallet+31 && farm.shipping.Value == 0 && !game.World.ShippingSignalRaised
                && JsonUtility.ToJson(farm.shipping.LastReceipt)==booked,"empty night changed the last payment or receipt");
            AtShippingChest();
            yield return ClickVisible("查看出货单");
            CheckDispatchSheet(arrival);
            yield return ClickVisible("返回出货箱");
            game.Hud.Close();
            CheckDispatchBoundaries();
            Debug.Log($"SPROUT_DISPATCH picked=6 cooked=2 fresh=1 jars=2 payout=31 receiptDay={arrival} emptyNight=true flag=true screen={Screen.width}x{Screen.height}");
        }

        void CheckDispatchSheet(int day)
        {
            Need(game.Hud.Panel == ScreenPanel.ShippingReceipt,"latest receipt did not open");
            var date = GameObject.Find("结算日");
            var total = GameObject.Find("实收合计");
            Need(date && date.GetComponent<Text>().text==FarmCalendar.On(day).Label && total && total.GetComponent<Text>().text=="31 枚",
                "receipt header date or amount disagrees with settled payment");
            void CheckLine(string id,string name,int qty,int price)
            {
                var entry = GameObject.Find($"出货明细-{id}-{price}");
                Need(entry,"receipt row missing: "+id);
                var labels = entry.GetComponentsInChildren<Text>();
                bool Has(string widget,string value) => labels.Any(t=>t.name==widget && t.text==value);
                Need(Has("货名",name) && Has("数量单价",$"{qty} × {price} 枚") && Has("小计",$"{qty*price} 枚")
                    && entry.GetComponentsInChildren<Image>().Any(i=>i.sprite && i.sprite.texture.name==id),
                    "name, icon or price calculation incorrect for "+id);
            }
            CheckLine("mandarin","蜜橘",1,5);
            CheckLine("mandarin_jam","蜜橘果酱",2,13);
        }

        void WriteCameraPicture(Camera eye, string name)
        {
            int width = Screen.width, height = Screen.height;
            var target = RenderTexture.GetTemporary(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var previous = RenderTexture.active;
            var image = new Texture2D(width, height, TextureFormat.RGBA32, false, false);
            try
            {
                var request = new UniversalRenderPipeline.SingleCameraRequest { destination = target };
                Need(RenderPipeline.SupportsRenderRequest(eye, request), "URP camera readback unavailable");
                RenderPipeline.SubmitRenderRequest(eye, request);
                RenderTexture.active = target;
                image.ReadPixels(new Rect(0, 0, width, height), 0, 0, false);
                SavePlayerPicture(name, image, true);
            }
            finally
            {
                Destroy(image);
                RenderTexture.active = previous;
                RenderTexture.ReleaseTemporary(target);
            }
        }

        IEnumerator DispatchFlagPicture(string name) =>
            PropDetailPicture(name, game.World.Shipping, .60f, .96f);

        IEnumerator PropDetailPicture(string name, Vector3 positionOnGround, float focusHeight, float size,
            bool offscreen = false, bool movePlayer = true, Vector3? viewDirection = null)
        {
            if (!CaptureRequested(name)) yield break;
            var eye = game.World.View;
            var canvas = GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            var farmer = game.Player;
            var position = farmer.position;
            var rotation = farmer.rotation;
            var eyePosition = eye.transform.position;
            var eyeRotation = eye.transform.rotation;
            float zoom = eye.orthographicSize;
            bool enabledGame = game.enabled, enabledCanvas = canvas.enabled;
            try
            {
                if (movePlayer) game.Warp(positionOnGround + new Vector3(-1.8f,0,-.6f));
                game.enabled = false;
                canvas.enabled = false;
                var aim = positionOnGround + Vector3.up*focusHeight;
                var direction = (viewDirection ?? new Vector3(.72f,.56f,-1f)).normalized;
                eye.transform.SetPositionAndRotation(aim+direction*4,Quaternion.LookRotation(-direction));
                eye.orthographicSize = size;
                if (offscreen)
                {
                    yield return rendered;
                    WriteCameraPicture(eye, name);
                }
                else yield return Picture(name);
            }
            finally
            {
                game.Warp(position);
                farmer.rotation = rotation;
                eye.transform.SetPositionAndRotation(eyePosition,eyeRotation);
                eye.orthographicSize = zoom;
                game.enabled = enabledGame;
                canvas.enabled = enabledCanvas;
            }
        }

        void CheckPropSurfaces()
        {
            int grain = Shader.PropertyToID("_WorkshopGrain");
            var brush = Resources.Load<Texture2D>("HarborArt/CottageSurfaces");
            Need(brush && brush.mipmapCount > 1, "the props need the shared mipmapped workshop mask");
            foreach (var key in new[] { "ShippingChest", "FlowerBox", "MarketOrderSign" })
            {
                var root = game.transform.Find(key);
                Need(root, "missing workshop prop " + key);
                // The chest flag is a separate rigid part with its original flat finish.
                var panel = System.Array.Find(root.GetComponentsInChildren<MeshRenderer>(true),
                    renderer => renderer.sharedMaterial && renderer.sharedMaterial.HasProperty(grain) &&
                        renderer.sharedMaterial.GetTexture(grain) == brush);
                Need(panel && panel.sharedMaterial.IsKeywordEnabled("HARBOR_WORKSHOP_UV") &&
                    panel.sharedMaterials.Length == 1, "missing workshop material on " + key);
                var mesh = panel.GetComponent<MeshFilter>().sharedMesh;
                Need(mesh && mesh.subMeshCount == 1 &&
                    mesh.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord0) &&
                    mesh.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord1),
                    "missing painted UVs on " + key);
            }
            Debug.Log($"SPROUT_PROP_SURFACES count=3 texture={brush.name} format={brush.format} mips={brush.mipmapCount}");
        }

        static void CheckDispatchBoundaries()
        {
            // Open a pre-receipt save with its original per-piece prices and settle it normally.
            var box = JsonUtility.FromJson<ShippingBox>("{\"items\":[{\"cropId\":\"radish\",\"unitPrice\":4}],\"lastSettledDay\":2}");
            int wallet = 0, stock = 4;
            Need(box.LastReceipt == null && box.Count("radish")==1 && box.Settle(3,ref wallet)==4 && wallet==4,
                "legacy save lost its pending cargo or invented a receipt");
            var first = JsonUtility.ToJson(box.LastReceipt);
            Need(box.Deposit("mandarin_jam",13,ref stock) && box.Deposit("mandarin_jam",17,ref stock)
                && box.Deposit("mandarin_jam",13,ref stock) && box.Deposit("mandarin_jam",22,ref stock)
                && box.Withdraw("mandarin_jam",ref stock) && stock==1 && box.Value==43,
                "withdrawal must remove the latest price lot");
            // Alternative under comparison: apply the new 17-coin catalogue price to every stored jar.
            int repriced = box.Count("mandarin_jam") * 17;
            Need(repriced == 51 && repriced - box.Value == 8,"locked-price and current-price alternatives must differ");
            wallet = int.MaxValue-42;
            Need(box.Settle(4,ref wallet)==0 && wallet==int.MaxValue-42 && box.Count("mandarin_jam")==3
                && box.lastSettledDay==3 && JsonUtility.ToJson(box.LastReceipt)==first,
                "failed settlement lost goods, the retry date or the prior receipt");
            wallet--;
            Need(box.Settle(4,ref wallet)==43 && wallet==int.MaxValue && box.Count("mandarin_jam")==0,
                "same-day retry failed after room for payment became available");
            var receipt = box.LastReceipt;
            Need(receipt.day==4 && receipt.total==43 && receipt.lines.Count==2 &&
                receipt.lines.Any(l=>l.itemId=="mandarin_jam" && l.unitPrice==13 && l.quantity==2 && l.Amount==26) &&
                receipt.lines.Any(l=>l.itemId=="mandarin_jam" && l.unitPrice==17 && l.quantity==1 && l.Amount==17),
                "distinct price lots were merged or historic prices were lost");
            string settled = JsonUtility.ToJson(receipt);
            Need(box.Settle(4,ref wallet)==0 && box.Settle(5,ref wallet)==0 && wallet==int.MaxValue
                && JsonUtility.ToJson(box.LastReceipt)==settled,"settled receipt was overwritten or paid twice");
            Debug.Log($"SPROUT_DISPATCH_RULE lots=13x2,17x1 locked={receipt.total} repriced={repriced} withdrawnLatest=true overflowRetry=true legacy=true");
        }
    }
}
