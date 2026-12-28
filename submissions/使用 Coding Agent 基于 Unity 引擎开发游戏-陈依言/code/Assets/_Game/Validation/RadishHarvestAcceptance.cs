using System;
using System.Collections;
using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        Transform FieldPlant(int cell,string name)
        {
            var middle=HarborWorld.Center(cell);
            foreach(Transform child in game.transform)
                if(child.name==name && child.gameObject.activeInHierarchy &&
                   (new Vector2(child.position.x-middle.x,child.position.z-middle.z)).sqrMagnitude<.001f)return child;
            return null;
        }

        int VisibleRipeRadishes()
        {
            int count=0;
            foreach(var node in game.GetComponentsInChildren<Transform>())
                if(node.name=="RadishRipe")count++;
            return count;
        }

        void AimRoot(int cell)
        {
            var middle=HarborWorld.Center(cell);
            game.SelectTool(GardenTool.Pick);
            game.Warp(middle+new Vector3(-.66f,0,-.18f));
            game.Player.rotation=Quaternion.LookRotation(Vector3.ProjectOnPlane(middle-game.Player.position,Vector3.up));
            testPointer.position=game.World.View.WorldToScreenPoint(middle);
        }

        void CheckReceipt(int amount)
        {
            var panel=GameObject.Find("Harvest receipt");
            if(amount==0){Need(!panel,"a pickup receipt appeared before any produce entered the basket");return;}
            Need(panel,"harvest receipt did not acknowledge the basket");
            var labels=panel.GetComponentsInChildren<Text>();
            Need(Array.Exists(labels,t=>t.name=="Harvest item" && t.text=="小萝卜")
                && Array.Exists(labels,t=>t.name=="Harvest gain" && t.text=="+"+amount),"wrong crop or count on the harvest receipt");
        }

        IEnumerator RejectedRoot(int cell,string model)
        {
            AimRoot(cell);
            var before=FieldPlant(cell,model);
            Need(before,"missing rejection fixture "+model);
            var position=before.position;
            var plot=game.State.plots[cell];
            string expectedReason=game.State.HarvestBlockReason(plot,game.State.Definition(plot.crop));
            int amount=game.State.Item("radish").produce, nights=plot.nights;
            testPointer.Click();
            for(int frame=0;frame<60;frame++)
            {
                yield return null;
                Need(!game.RootPullPlant && before && before.position==position,"refused root moved or entered a hand");
                if(frame>=2 && !game.Working) break;
            }
            Need(!game.Working && FieldPlant(cell,model)==before && game.State.plots[cell].crop=="radish"
                && game.State.plots[cell].nights==nights && game.State.Item("radish").produce==amount,"a refused crop changed state");
            var feedback=GameObject.Find("Feedback");
            Need(feedback && feedback.GetComponentInChildren<Text>().text==expectedReason,
                 "the failed mouse action did not explain why the plant stayed put: "+expectedReason);
            CheckReceipt(0);
        }

        IEnumerator ReachForRoot(int cell,Transform original,bool takeFieldPhoto=false)
        {
            AimRoot(cell);
            testPointer.Click();
            for(int frame=0;frame<7 && !game.Working;frame++)yield return null;
            Need(game.Working && original,"tool press failed to start a radish pull");
            if(takeFieldPhoto)yield return RadishPortrait(original,"48-RadishBed");
            var feedback=GameObject.Find("Feedback");
            Need(!feedback,"a previous refusal was still shown during a successful root harvest");
            testPointer.Click();
            bool sawSoil=false;
            for(int frame=0;frame<75 && game.RootPullProgress<.68f && game.Working;frame++)
            {
                yield return null;
                if(sawSoil || game.RootPullProgress<.40f || game.RootPullProgress>.58f)continue;
                Mesh shared=null;
                foreach(Transform part in game.transform)
                {
                    if(part.name!="Work feedback" || !part.gameObject.activeInHierarchy)continue;
                    var mesh=part.GetComponent<MeshFilter>().sharedMesh;
                    Need(mesh && mesh.name=="Root soil clod" && (!shared || shared==mesh),"uprooting used a different dirt mesh");
                    shared=mesh;
                }
                sawSoil=shared;
            }
            Need(sawSoil,"lifting the radish displayed no soil crumbs");
            Need(game.Working && game.RootPullProgress>=.68f && game.RootPullPlant==original,
                 "did not lift the field's original radish at the harvest pose: "+game.RootPullProgress);
            Need(game.State.plots[cell].crop=="radish" && game.State.Item("radish").produce==0,
                 "inventory or crop changed before reaching the basket");
            CheckReceipt(0);
        }

        IEnumerator RadishPortrait(Transform root, string fieldShot)
        {
            const string close="50-RadishRootDetail";
            bool detail=fieldShot=="49-RadishLift" && CaptureRequested(close);
            if(!detail && !CaptureRequested(fieldShot))yield break;
            var camera=game.World.View;
            var canvas=GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            var position=camera.transform.position;var rotation=camera.transform.rotation;
            float size=camera.orthographicSize,rate=Time.timeScale;
            bool running=game.enabled,hud=canvas.enabled;
            try
            {
                game.enabled=false;Time.timeScale=0;
                if(CaptureRequested(fieldShot)){yield return rendered;WritePlayerPicture(fieldShot);}
                if(detail)
                {
                    var bounds=root.GetComponentInChildren<MeshRenderer>().bounds;
                    var direction=new Vector3(.43f,.24f,-1).normalized;
                    var aim=Vector3.Lerp(bounds.center,game.Player.position+Vector3.up*.94f,.34f);
                    camera.transform.SetPositionAndRotation(aim+direction*6,Quaternion.LookRotation(-direction));
                    camera.orthographicSize=Mathf.Max(.92f,bounds.extents.y*1.58f);canvas.enabled=false;
                    yield return rendered;
                    WritePlayerPicture(close);
                }
            }
            finally
            {
                camera.transform.SetPositionAndRotation(position,rotation);camera.orthographicSize=size;
                canvas.enabled=hud;game.enabled=running;Time.timeScale=rate;
            }
        }

        IEnumerator ApproachRadish(int cell)
        {
            var center=HarborWorld.Center(cell);
            var start=center+Vector3.back*1.80f;
            var crop=FieldPlant(cell,"RadishRipe");
            var initialCropPosition=crop.position;
            int stock=game.State.Item("radish").produce;
            void PointFromStart()
            {
                game.Warp(start);
                game.Player.rotation=Quaternion.LookRotation(Vector3.forward);
                testPointer.position=game.World.View.WorldToScreenPoint(center);
            }
            float DistanceXZ(Vector3 a, Vector3 b) => new Vector2(a.x-b.x,a.z-b.z).magnitude;

            PointFromStart();
            Need(game.Reachable(cell),"the far approach must start within interactive range");
            var barrier=new GameObject("Temporary harvest approach barrier");
            barrier.transform.SetParent(game.transform);
            barrier.transform.position=start+new Vector3(0,.72f,.68f);
            var wall=barrier.AddComponent<BoxCollider>();
            wall.size=new Vector3(2.3f,1.44f,.18f);
            Physics.SyncTransforms();
            float blockedMove;
            try
            {
                Need(wall.Raycast(new Ray(start+Vector3.up*.72f,Vector3.forward),out _,1.2f),"the collider missed the approach lane");
                testPointer.Click();
                for(int frame=0;frame<100;frame++)
                {
                    yield return null;
                    Need(crop && Vector3.Distance(crop.position,initialCropPosition)<.001f
                        && game.State.Item("radish").produce==stock,"reached through the approach barrier");
                    if(frame>2 && !game.Working)break;
                }
                var feedback=GameObject.Find("Feedback");
                Need(feedback && feedback.GetComponentInChildren<Text>().text=="换一侧靠近菜畦",
                    "the blocked click did not reach the collision check");
                blockedMove=DistanceXZ(game.Player.position,start);
                Need(!game.Working && !game.RootPullPlant && game.State.Ripe(game.State.plots[cell])
                    && blockedMove<.57f,"the controller crossed the barrier or remained stuck in the action");
            }
            finally
            {
                wall.enabled=false;
                Destroy(barrier);
                Physics.SyncTransforms();
            }

            PointFromStart();
            var parts=game.Player.GetComponentsInChildren<MeshRenderer>();
            var chest=Array.Find(parts,r=>r.name=="FarmerBody");
            var left=Array.Find(parts,r=>r.name=="FarmerBootL");
            var right=Array.Find(parts,r=>r.name=="FarmerBootR");
            Need(chest && left && right,"physical approach needs the rig's visible body and boots");
            testPointer.Click();
            float largestBodyOffset=0,largestBootOffset=0;
            int walkingFrames=0;
            for(int frame=0;frame<110;frame++)
            {
                yield return null;
                var motor=game.Player.position;
                largestBodyOffset=Mathf.Max(largestBodyOffset,DistanceXZ(chest.bounds.center,motor));
                largestBootOffset=Mathf.Max(largestBootOffset,DistanceXZ(left.bounds.center,motor),DistanceXZ(right.bounds.center,motor));
                if(game.RootPullPlant && game.RootPullProgress==0 && DistanceXZ(motor,start)>.01f)
                {
                    walkingFrames++;
                    Need(crop && Vector3.Distance(crop.position,initialCropPosition)<.001f,"plant moved before the farmer reached it");
                }
                if(frame>2 && !game.Working)break;
            }
            float travelled=DistanceXZ(game.Player.position,start);
            Need(!game.Working && walkingFrames>0 && travelled>.75f && travelled<1.40f
                && largestBodyOffset<HarborWorld.Spacing && largestBootOffset<HarborWorld.Spacing
                && game.State.Item("radish").produce==stock+1 && string.IsNullOrEmpty(game.State.plots[cell].crop),
                $"far harvest failed: walking {walkingFrames}, movement {travelled}, body {largestBodyOffset}, boots {largestBootOffset}");
            Debug.Log(FormattableString.Invariant($"SPROUT_ROOT_APPROACH start=1.80 motorTravel={travelled:F3} blockedTravel={blockedMove:F3} bodyOffset={largestBodyOffset:F3} bootOffset={largestBootOffset:F3} collider=true retryPaid=1"));
        }

        IEnumerator FirstRadishHarvest()
        {
            const int cell=0;
            float oldZoom=game.World.View.orthographicSize;
            game.World.SetZoom(4.05f);
            var bag=game.State.Item("radish");
            Need(bag.produce==0,"expected the first radish harvest");
            bag.produce=FarmState.StackLimit;
            yield return RejectedRoot(cell,"RadishRipe");
            bag.produce=0;

            AimRoot(cell);game.Save();
            var original=FieldPlant(cell,"RadishRipe");
            Need(original && game.State.Ripe(game.State.plots[cell]),"mature stand missing at opening harvest");
            var rest=original.position;
            // The ivory tip is the lowest vertex of the authored, unrotated radish.
            // A rotated bounding box can extend below the actual tip once the hand tilts it.
            var tip=new Vector3(.055f,-.432f,-.018f);
            float buried=original.TransformPoint(tip).y;
            int originalCount=VisibleRipeRadishes();
            Need(Mathf.Abs(buried-original.GetComponentInChildren<MeshRenderer>().bounds.min.y)<.018f,
                 "radish tip no longer matches the imported mesh");
            var bed=game.transform.Find("Plot 1-1").GetComponent<MeshRenderer>().bounds;
            Need(buried<bed.max.y-.15f,"the planted radish should have a root buried in soil");

            // Replay the other commit policy against exactly the same farm snapshot.
            var early=JsonUtility.FromJson<FarmState>(JsonUtility.ToJson(game.State));
            early.Bind(game.State.crops);
            Need(early.Tend(cell,GardenTool.Pick,null,out _),"counterfactual early pickup was refused");
            var earlyReload=JsonUtility.FromJson<FarmState>(JsonUtility.ToJson(early));
            earlyReload.Bind(early.crops);
            Need(earlyReload.Item("radish").produce==1 && string.IsNullOrEmpty(earlyReload.plots[cell].crop),
                 "reloading an early-committed snapshot should keep the premature pickup");
            yield return ReachForRoot(cell,original,true);
            float exposed=original.TransformPoint(tip).y;
            Need(VisibleRipeRadishes()==originalCount,"a second radish appeared while the farmer lifted the crop");
            Need(exposed>bed.max.y,"root tip is still buried at the lift pose: "+exposed+" vs "+bed.max.y);
            yield return RadishPortrait(original,"49-RadishLift");
            game.Reload();
            yield return null;
            var returned=FieldPlant(cell,"RadishRipe");
            Need(!game.Working && !game.RootPullPlant && returned && Vector3.Distance(returned.position,rest)<.001f
                && VisibleRipeRadishes()==originalCount && game.State.Ripe(game.State.plots[cell]) && game.State.Item("radish").produce==0,
                "loading before basket contact lost the root or credited the basket");
            Debug.Log("SPROUT_ROOT_TIMING sameInterruptedPull=true pressPaid=1 pressRipe=0 basketPaid=0 basketRipe=1");

            yield return ReachForRoot(cell,returned);
            for(int frame=0;frame<18 && game.State.Item("radish").produce==0;frame++)yield return null;
            Need(game.Working && game.State.Item("radish").produce==1 && string.IsNullOrEmpty(game.State.plots[cell].crop),
                 "pull failed to commit exactly once before the recovery pose");
            CheckReceipt(1);
            game.Reload();
            yield return null;
            CheckReceipt(0);
            Need(!game.Working && !game.RootPullPlant && !FieldPlant(cell,"RadishRipe")
                && VisibleRipeRadishes()==originalCount-1 && game.State.Item("radish").produce==1 && string.IsNullOrEmpty(game.State.plots[cell].crop),
                "reloading after basket contact lost or duplicated the pickup");

            yield return ApproachRadish(1);CheckReceipt(1);
            yield return Work(2,GardenTool.Pick);CheckReceipt(2);
            if(CaptureRequested("51-RadishBasketGain")){yield return rendered;WritePlayerPicture("51-RadishBasketGain");}
            game.OpenFieldPanel(ScreenPanel.Bag);CheckReceipt(0);game.Hud.Close();
            yield return Work(4,GardenTool.Pick);
            Need(game.State.Item("radish").produce==4,"repeated input granted extra radishes");
            game.World.SetZoom(oldZoom);
            Debug.Log(FormattableString.Invariant($"SPROUT_ROOT_PULL beforeY={buried:F3} liftedY={exposed:F3} soilY={bed.max.y:F3} originalMesh=true rejected=2 reload=before,after receipt=1,2 picks=4 produce=4 screen={Screen.width}x{Screen.height}"));
        }
    }
}
