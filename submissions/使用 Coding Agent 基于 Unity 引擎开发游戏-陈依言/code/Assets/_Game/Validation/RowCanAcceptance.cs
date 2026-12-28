using System;
using System.Collections;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        int WetMask()
        {
            int mask=0;
            for(int cell=0;cell<game.State.plots.Length;cell++)
                if(game.State.plots[cell].wet)mask|=1<<cell;
            return mask;
        }

        void AimRowCan(int cell)
        {
            var center=HarborWorld.Center(cell);
            game.Warp(center+new Vector3(-.70f,0,.48f));
            game.Player.rotation=Quaternion.LookRotation(Vector3.right);
            testPointer.position=game.World.View.WorldToScreenPoint(center);
        }

        IEnumerator TapWater(int cell)
        {
            AimRowCan(cell);
            int before=WetMask();
            Need((before & (1<<cell))==0,"the single-cell control needs dry soil");
            testPointer.Click();
            for(int frame=0;frame<40 && !game.State.plots[cell].wet;frame++)yield return null;
            Need(WetMask()==(before | (1<<cell)),"a tap missed or watered a neighbour at "+cell);
            for(int frame=0;frame<24 && game.Working;frame++)yield return null;
            Need(!game.Working && !game.ChargingWater,"the tap left the tool busy");
        }

        IEnumerator HoldWater(int cell)
        {
            AimRowCan(cell);
            testPointer.Hold();
            for(int frame=0;frame<5 && !game.ChargingWater;frame++)yield return null;
            Need(game.ChargingWater && game.WaterCharge01<1f && game.WaterPreviewMask==(1<<cell),
                "pressing dry soil did not start a single-cell preview at "+cell);
        }

        IEnumerator WaitForRow(int expected)
        {
            for(int frame=0;frame<60 && game.WaterCharge01<1f;frame++)yield return null;
            Need(game.ChargingWater && game.WaterCharge01>=1f && game.WaterPreviewMask==expected &&
                game.World.WateringPreviewMask==expected,"charged row did not match its field overlay: "+
                game.WaterPreviewMask+" / "+game.World.WateringPreviewMask+" expected "+expected);
        }

        void PointAtFieldCell(int cell)
        {
            testPointer.position=game.World.View.WorldToScreenPoint(HarborWorld.Center(cell));
        }

        int FollowReleasePointer(int initialCell)
        {
            Need(game.World.GroundPointer(testPointer.position,out var point),"release pointer missed the ground");
            int releaseCell=game.World.GridAt(point);
            Need(releaseCell==9 && releaseCell!=initialCell && game.Reachable(releaseCell),"both possible rows must be reachable");
            var delta=HarborWorld.Center(releaseCell)-game.Player.position;
            Need(delta.x>Mathf.Abs(delta.z),"the counterfactual release should also aim east");
            var comparison=JsonUtility.FromJson<FarmState>(JsonUtility.ToJson(game.State));
            comparison.Bind(game.State.crops);
            int mask=comparison.RowWateringMask(releaseCell,Vector2Int.right,true),changed=0;
            for(int i=0;i<comparison.plots.Length;i++)
            {
                bool wasWet=comparison.plots[i].wet;
                if((mask&(1<<i))!=0)comparison.Tend(i,GardenTool.Water,null,out _);
                if(comparison.plots[i].wet!=wasWet)changed|=1<<i;
            }
            return changed;
        }

        IEnumerator RowCanCancellations(int cell)
        {
            int before=WetMask();
            yield return HoldWater(cell);
            game.OpenFieldPanel(ScreenPanel.Bag);
            testPointer.Release();
            yield return null;yield return null;
            Need(game.Hud.Panel==ScreenPanel.Bag && !game.ChargingWater,"inventory did not interrupt irrigation");
            game.Hud.Close();

            yield return HoldWater(cell);
            game.SelectTool(GardenTool.Hoe);
            testPointer.Release();
            yield return null;yield return null;
            Need(game.Tool==GardenTool.Hoe && !game.ChargingWater,"changing tools retained the old watering request");
            game.SelectTool(GardenTool.Water);

            yield return HoldWater(cell);
            var right=Vector3.ProjectOnPlane(game.World.View.transform.right,Vector3.up).normalized;
            var forward=Vector3.ProjectOnPlane(game.World.View.transform.forward,Vector3.up).normalized;
            game.RouteInput=new Vector2(Vector3.Dot(Vector3.forward,right),Vector3.Dot(Vector3.forward,forward));
            for(int frame=0;frame<55 && game.ChargingWater;frame++)yield return null;
            game.RouteInput=null;
            testPointer.Release();
            yield return null;yield return null;
            Need(!game.Reachable(cell) && !game.ChargingWater,"the watering gesture survived walking out of reach");

            yield return HoldWater(cell);
            var basket=(RectTransform)NamedButton("竹篮").transform;
            testPointer.position=RectTransformUtility.WorldToScreenPoint(null,basket.TransformPoint(basket.rect.center));
            yield return null;yield return null;
            testPointer.Release();
            // Wait past tool contact so an unintended delayed action cannot pass the cancellation check.
            for(int frame=0;frame<24;frame++)yield return null;
            Need(!game.ChargingWater && !game.Working && game.World.WateringPreviewMask==0 &&
                game.Hud.Panel==ScreenPanel.None && WetMask()==before,"a cancelled gesture watered soil or left a ghost");
        }

        Bounds CheckHeldCan(bool upgraded)
        {
            var parts=game.Player.GetComponentsInChildren<Transform>(true);
            var expected=Array.Find(parts,t=>t.name==(upgraded?"LongSpoutCan":"Can"));
            var hidden=Array.Find(parts,t=>t.name==(upgraded?"Can":"LongSpoutCan"));
            Need(expected && expected.gameObject.activeInHierarchy &&
                (!hidden || !hidden.gameObject.activeInHierarchy),"equipped watering-can model did not match the purchase");
            var meshes=expected.GetComponentsInChildren<MeshRenderer>();
            Need(meshes.Length>0 && Array.TrueForAll(meshes,m=>m.enabled),"equipped watering can has no visible meshes");
            var bounds=meshes[0].bounds;
            for(int i=1;i<meshes.Length;i++)bounds.Encapsulate(meshes[i].bounds);
            return bounds;
        }

        MeshRenderer WaterStreamAtImpact(int cells)
        {
            var streams=Array.FindAll(game.GetComponentsInChildren<MeshRenderer>(true),m=>m.name=="Watering can stream");
            Need(streams.Length==1 && streams[0].enabled && game.PouringCells==cells,"expected a single active water-stream renderer");
            var stream=streams[0];
            var mesh=stream.GetComponent<MeshFilter>().sharedMesh;
            Need(mesh && mesh.vertexCount>0 && mesh.subMeshCount==1 && stream.sharedMaterials.Length==1,"water-stream mesh or material missing");
            int reached=0;
            foreach(var vertex in mesh.vertices)
            {
                var point=stream.transform.TransformPoint(vertex);
                int i=game.World.GridAt(point);
                if(i<0 || point.y>.32f)continue;
                var delta=point-HarborWorld.Center(i);
                if(delta.x*delta.x+delta.z*delta.z<.12f)reached|=1<<i;
            }
            Need((reached&cells)==cells,"one of the selected beds had no stream near its soil on impact: "+reached);
            CheckFieldFeedback(12,true);
            return stream;
        }

        IEnumerator CompareWaterStream(MeshRenderer stream)
        {
            const string before="47-RowCanSplashOnly",after="45-RowCanPour";
            if(!CaptureRequested(before) && !CaptureRequested(after))yield break;
            // Keep the same camera, planted crop, hand pose and twelve contact splashes for both exposures.
            float rate=Time.timeScale;
            bool wasRunning=game.enabled;
            try
            {
                game.enabled=false;
                Time.timeScale=0;
                if(CaptureRequested(before))
                {
                    stream.enabled=false;
                    yield return rendered;
                    WritePlayerPicture(before);
                }
                stream.enabled=true;
                if(CaptureRequested(after))
                {
                    yield return rendered;
                    WritePlayerPicture(after);
                }
            }
            finally
            {
                stream.enabled=true;
                Time.timeScale=rate;
                game.enabled=wasRunning;
            }
        }

        IEnumerator CanDetail(Bounds bounds)
        {
            const string name="46-RowCanDetail";
            if(!CaptureRequested(name))yield break;
            var view=game.World.View;
            var canvas=GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            var pos=view.transform.position;var rot=view.transform.rotation;
            float size=view.orthographicSize;
            bool hadHud=canvas.enabled;
            try
            {
                game.enabled=false;canvas.enabled=false;
                var offset=(game.Player.right+.56f*game.Player.forward+Vector3.up*.36f).normalized;
                var aim=bounds.center+Vector3.up*.12f;
                view.transform.SetPositionAndRotation(aim+offset*4f,Quaternion.LookRotation(-offset));
                view.orthographicSize=Mathf.Max(.49f,bounds.extents.magnitude*1.32f);
                yield return rendered;
                WritePlayerPicture(name);
            }
            finally
            {
                view.transform.SetPositionAndRotation(pos,rot);view.orthographicSize=size;
                canvas.enabled=hadHud;game.enabled=true;
            }
        }

        IEnumerator RowCanSeason()
        {
            const int first=4;
            const int row=(1<<4)|(1<<5)|(1<<6);
            var farm=game.State;
            for(int day=0;day<28 && (farm.IsRainy || farm.RainTomorrow || (WetMask()&row)!=0);day++)yield return SleepAndCheckMorning();
            Need(!farm.IsRainy && !farm.RainTomorrow && (WetMask()&row)==0 && !farm.HasRowCan,"expected the starter can and two dry days");

            Trade();
            for(int i=0;i<3;i++)Press("购买小萝卜种");
            game.Hud.Close();game.Hud.Open(ScreenPanel.Bag);Press("选用小萝卜种");
            for(int i=first;i<first+3;i++)
            {
                Need(farm.plots[i].tilled && string.IsNullOrEmpty(farm.plots[i].crop),"radish comparison bed occupied: "+i);
                yield return Work(i,GardenTool.Seed);
            }
            game.SelectTool(GardenTool.Water);
            yield return null;
            CheckHeldCan(false);
            int ordinaryTaps=0;
            for(int cell=first;cell<first+3;cell++)
            {
                yield return TapWater(cell);ordinaryTaps++;
                Need(farm.plots[cell].nights==0,"watering alone grew a seed");
            }
            yield return SleepAndCheckMorning();
            for(int cell=first;cell<first+3;cell++)Need(farm.plots[cell].nights==1 && !farm.plots[cell].wet,"a tapped bed missed its wet night");

            Trade();int wallet=farm.coins;
            Need(wallet>=FarmState.RowCanPrice,"market trip earned too little for a watering-can upgrade");
            yield return ClickVisible("改装长嘴水壶");
            game.BuyRowCan();
            Need(farm.HasRowCan && !farm.CanBuyRowCan && wallet-farm.coins==FarmState.RowCanPrice &&
                !NamedButton("改装长嘴水壶"),"the upgrade was paid twice or was still offered");
            game.Hud.Close();game.Reload();farm=game.State;
            Need(farm.HasRowCan && farm.coins==wallet-FarmState.RowCanPrice,"ownership or wallet reverted on reload");
            float oldZoom=game.World.View.orthographicSize;
            game.World.SetZoom(3.4f);
            game.SelectTool(GardenTool.Water);
            yield return TapWater(8);
            yield return RowCanCancellations(first);

            // In the backing array cell 4 follows 3. Keep it dry to catch row wrapping.
            int before=WetMask();
            const int edge=(1<<2)|(1<<3);
            Need((before&(edge|row))==0,"edge comparison or spillover sentinel already wet");
            yield return HoldWater(2);yield return WaitForRow(edge);
            testPointer.Release();
            for(int frame=0;frame<40 && (WetMask()&edge)!=edge;frame++)yield return null;
            Need(WetMask()==(before|edge),"watering wrapped around the field edge");
            for(int frame=0;frame<24 && game.Working;frame++)yield return null;

            // Point off the original row while still holding. A cursor-following row would start at 9.
            before=WetMask();
            yield return HoldWater(first);
            PointAtFieldCell(9);
            yield return WaitForRow(row);
            Need(WetMask()==before,"holding the can changed soil before release");
            if(CaptureRequested("44-RowCanReady"))yield return Picture("44-RowCanReady");
            int follow=FollowReleasePointer(first);
            Need(follow==((1<<9)|(1<<10)),"unexpected beds for the release-following replay: "+follow);
            testPointer.Release();
            for(int frame=0;frame<40 && (WetMask()&row)!=row;frame++)yield return null;
            Need(WetMask()==(before|row) && game.Working && !game.ChargingWater,"release did not match the latched field row");
            var stream=WaterStreamAtImpact(row);
            int vertexCount=stream.GetComponent<MeshFilter>().sharedMesh.vertexCount;
            Debug.Log("SPROUT_CAN_AIM pressed=4 released=9 followCells=9,10 lockedCells=4,5,6 followWrong=2 lockedWrong=0");
            var can=CheckHeldCan(true);
            yield return CompareWaterStream(stream);
            yield return CanDetail(can);
            for(int frame=0;frame<24 && game.Working;frame++)yield return null;
            Need(!game.Working && game.PouringCells==0 && !stream.enabled,"water continued flowing after the pour");
            for(int i=first;i<first+3;i++)Need(farm.plots[i].nights==1,"a charged pour grew a crop early");

            AimRowCan(first);
            testPointer.Click();
            for(int frame=0;frame<20;frame++)
            {
                yield return null;
                Need(!game.Working && game.PouringCells==0 && !stream.enabled,"tapping wet soil animated another pour");
            }
            Need(!game.ChargingWater && WetMask()==(before|row),"tapping wet soil changed a neighbouring bed");
            Debug.Log($"SPROUT_ROW_STREAM beds=3 renderer=1 contactVertices={vertexCount} sharedSplashes=12 finishedOff=true wetTapIdle=true");

            game.Reload();farm=game.State;
            Need(farm.HasRowCan && WetMask()==(before|row),"saved irrigated rows changed on reload");
            yield return SleepAndCheckMorning();
            for(int i=first;i<first+3;i++)Need(farm.Ripe(farm.plots[i]) && farm.plots[i].nights==2,"row watering missed or doubled overnight growth");
            game.World.SetZoom(oldZoom);
            Debug.Log($"SPROUT_ROW_CAN price={wallet-farm.coins} taps={ordinaryTaps} hold=1 beds=3 wetNights=2 clipped=2 driftLocked=true cancelled=4 mesh=true save=true screen={Screen.width}x{Screen.height}");
        }
    }
}
