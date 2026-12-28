using System;
using System.Collections;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        static bool HasSeedPacket(Transform root,Crop crop)
        {
            string key=crop.id+"_seed";
            return root && Array.Exists(root.GetComponentsInChildren<Image>(),
                icon=>icon.enabled && icon.sprite && icon.sprite.texture && icon.sprite.texture.name==key);
        }

        static int SeedOrderValue(string label)
        {
            var node=GameObject.Find(label);
            Need(node && node.TryGetComponent<Text>(out _),"seed order is missing "+label);
            var digits=Regex.Match(node.GetComponent<Text>().text,@"\d+");
            Need(digits.Success,"seed order label has no displayed amount: "+label);
            return int.Parse(digits.Value);
        }

        IEnumerator SelectSeedCount(int wanted)
        {
            const string label="所选种子袋数";
            int amount=SeedOrderValue(label);
            while(amount!=wanted)
            {
                int step=wanted>amount?1:-1;
                yield return ClickVisible(step>0?"增加袋数":"减少袋数");
                int after=SeedOrderValue(label);
                Need(after==amount+step,"seed quantity control did not move one bag");
                amount=after;
            }
        }

        void CheckSeedPurchaseLimits(FarmState old,FarmSave legacyFile)
        {
            var crop=old.Definition("radish");
            int wallet=old.coins,seeds=old.Item(crop.id).seeds;
            Need(old.Buy(crop,2),"could not buy several bags on a migrated v1 farm");
            legacyFile.Write(old);
            var restored=legacyFile.Read(old.crops);
            Need(restored.coins==wallet-2*crop.buy && restored.Item(crop.id).seeds==seeds+2 &&
                restored.plots[0].crop=="radish" && restored.plots[0].nights==1,"v1 farm lost bought seeds or its planted crop");

            FarmState Fixture()
            {
                var copy=JsonUtility.FromJson<FarmState>(JsonUtility.ToJson(game.State));
                copy.Bind(game.State.crops);
                copy.coins=8;
                copy.Item(crop.id).seeds=0;
                return copy;
            }
            var repeat=Fixture();var batch=Fixture();
            for(int i=0;i<3;i++)repeat.Buy(crop);
            Need(repeat.Item(crop.id).seeds==2 && repeat.coins==2 &&
                batch.MaxSeedPurchase(crop)==2 && !batch.Buy(crop,3) && batch.Item(crop.id).seeds==0 && batch.coins==8,
                "a rejected three-bag order must keep the eight coins; compare with two committed one-bag orders");
            batch.coins=int.MaxValue;
            batch.Item(crop.id).seeds=FarmState.StackLimit-1;
            Need(batch.MaxSeedPurchase(crop)==1 && !batch.Buy(crop,2) && !batch.Buy(crop,int.MaxValue) &&
                !batch.Buy(crop,0) && !batch.Buy(crop,-1) && batch.coins==int.MaxValue &&
                batch.Buy(crop,1) && !batch.Buy(crop) && batch.Item(crop.id).seeds==FarmState.StackLimit &&
                batch.coins==int.MaxValue-crop.buy,"seed stack overflow or invalid quantity affected the purse");
            var closed=FarmState.Create(game.State.crops);closed.coins=80;
            var pumpkin=closed.Definition("pumpkin");
            Need(closed.MaxSeedPurchase(pumpkin)==0 && !closed.Buy(pumpkin,3) && closed.coins==80 &&
                closed.Item(pumpkin.id).seeds==0,"market-gated seeds were sold before opening");
            Debug.Log("SPROUT_SEED_RULE requested=3 funds=8 repeatedPaid=6 repeatedBags=2 batchPaid=0 batchBags=0 cap=99 locked=true legacy=true");
        }

        IEnumerator SeedStandPortrait()
        {
            var stand=game.World.SeedDisplay;
            Need(game.State.Open && stand && stand.gameObject.activeInHierarchy,"the open market has no seed display");
            var meshes=stand.GetComponentsInChildren<MeshRenderer>();
            Need(meshes.Length==1 && meshes[0].enabled && meshes[0].sharedMaterials.Length==1,"seed stand did not use a single visible painted mesh");
            const string name="54-SeedStand";
            if(!CaptureRequested(name))yield break;
            var eye=game.World.View;
            var canvas=GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            Vector3 pos=eye.transform.position;Quaternion rot=eye.transform.rotation;
            float size=eye.orthographicSize;
            bool hud=canvas.enabled,running=game.enabled;
            try
            {
                game.enabled=false;canvas.enabled=false;
                var bounds=meshes[0].bounds;
                var direction=new Vector3(.17f,.36f,-1).normalized;
                eye.transform.SetPositionAndRotation(bounds.center+direction*3f,Quaternion.LookRotation(-direction));
                eye.orthographicSize=Mathf.Max(.43f,bounds.extents.x/eye.aspect*1.35f,bounds.extents.y*1.65f);
                yield return rendered;
                WritePlayerPicture(name);
            }
            finally
            {
                eye.transform.SetPositionAndRotation(pos,rot);eye.orthographicSize=size;
                canvas.enabled=hud;game.enabled=running;
            }
        }

        IEnumerator BuySupperSeeds()
        {
            var farm=game.State;
            var radish=farm.Definition("radish");var pumpkin=farm.Definition("pumpkin");
            int wallet=farm.coins;
            int rootBags=farm.Item(radish.id).seeds,pumpkinBags=farm.Item(pumpkin.id).seeds;
            const string open="选择袋数-radish",confirm="确认购买袋数";
            Need(wallet>=radish.buy*3+pumpkin.buy,"supper fixture cannot pay for its normal shopping list");
            yield return SeedStandPortrait();
            MarketCraftStudy();
            Trade();
            foreach(var crop in farm.fieldCrops)
            {
                var row=NamedButton("购买"+crop.name+"种");
                Need(row && HasSeedPacket(row.transform,crop),"market seed packet missing for "+crop.id);
            }
            yield return Picture("52-SeedMarket");

            yield return ClickVisible(open);
            yield return ClickVisible("选择四袋");
            Need(SeedOrderValue("所选种子袋数")==FarmState.Side && SeedOrderValue("种子订单合计")==4*radish.buy,
                "the one-row shortcut did not quote four bags");
            yield return ClickVisible("最多袋数");
            int capacity=farm.MaxSeedPurchase(radish);
            Need(SeedOrderValue("所选种子袋数")==capacity && SeedOrderValue("种子订单合计")==capacity*radish.buy,
                "maximum seed selection or displayed total disagreed with the purse");
            var cancelled=NamedButton(confirm).onClick;
            yield return ClickVisible("取消购买袋数");
            yield return ClickVisible(open);
            cancelled.Invoke();
            Need(farm.coins==wallet && farm.Item(radish.id).seeds==rootBags && NamedButton(confirm),"cancelled quote survived reopening");
            yield return SelectSeedCount(3);
            Need(SeedOrderValue("种子订单合计")==3*radish.buy,"three-bag quote did not show the full order price");
            // A debit arriving between the quote and the confirmation must not reduce the order silently.
            farm.coins=3*radish.buy-1;
            var expired=NamedButton(confirm).onClick;
            expired.Invoke();
            Need(farm.coins==3*radish.buy-1 && farm.Item(radish.id).seeds==rootBags && !NamedButton(confirm),
                "stale seed quote charged for a smaller order or stayed open");
            farm.coins=wallet;
            game.Hud.Refresh();game.Hud.Open(ScreenPanel.Market);

            yield return ClickVisible(open);yield return SelectSeedCount(3);
            yield return Picture("53-SeedQuantity");
            var paid=NamedButton(confirm).onClick;
            yield return ClickVisible(confirm);
            paid.Invoke();expired.Invoke();cancelled.Invoke();
            Need(farm.coins==wallet-3*radish.buy && farm.Item(radish.id).seeds==rootBags+3 && !NamedButton(confirm),
                "confirming or replaying a three-bag order bought the wrong amount");
            yield return ClickVisible("购买南瓜种");
            Need(farm.Item(pumpkin.id).seeds==pumpkinBags+1 && farm.coins==wallet-3*radish.buy-pumpkin.buy,
                "single-bag checkout did not finish in one click");
            game.Hud.Close();game.Reload();
            farm=game.State;
            Need(farm.Item(radish.id).seeds==rootBags+3 && farm.Item(pumpkin.id).seeds==pumpkinBags+1 &&
                farm.coins==wallet-3*radish.buy-pumpkin.buy,"reloading lost the seed order");

            game.Hud.Open(ScreenPanel.Bag);yield return ClickVisible("选用小萝卜种");
            var slot=GameObject.Find("Tool pockets").transform.Find("种子");
            Need(HasSeedPacket(slot,radish),"selected radish seeds used another packet in the tool belt");
            foreach(int cell in new[]{1,2,4})yield return Work(cell,GardenTool.Seed);
            game.Hud.Open(ScreenPanel.Bag);yield return ClickVisible("选用南瓜种");
            Need(HasSeedPacket(slot,pumpkin),"changing crops left the previous packet in the tool belt");
            yield return Work(0,GardenTool.Seed);
            yield return Picture("55-SeedSowing");
            game.Reload();farm=game.State;
            Need(farm.plots[0].crop==pumpkin.id && farm.plots[1].crop==radish.id && farm.plots[2].crop==radish.id &&
                farm.plots[4].crop==radish.id && farm.Item(radish.id).seeds==rootBags &&
                farm.Item(pumpkin.id).seeds==pumpkinBags && farm.coins==wallet-3*radish.buy-pumpkin.buy,
                "seed-to-field round trip failed or charged twice");
            Debug.Log($"SPROUT_SEED_SHOP single=1 bulk=3 paid={wallet-farm.coins} planted=4 cancelled=true stale=true replay=true saved=true packets=3 stand=true screen={Screen.width}x{Screen.height}");
        }
    }
}
