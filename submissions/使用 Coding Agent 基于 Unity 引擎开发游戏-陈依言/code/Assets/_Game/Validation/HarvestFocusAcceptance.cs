using System;
using System.Collections;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        IEnumerator CheckHarvestFocus()
        {
            const int first=4, second=5, pumpkin=9;
            var field=game.State;
            var camera=game.World.View;
            var module=EventSystem.current.GetComponent<StandaloneInputModule>();
            var oldInput=module.inputOverride;
            var oldRoute=game.RouteInput;
            var oldSprint=game.RouteSprint;
            var oldTool=game.Tool;
            testPointer=gameObject.AddComponent<HarborStudyPointer>();
            module.inputOverride=testPointer;
            testPointer.position=new Vector2(-200,-200);
            game.RouteInput=Vector2.zero;
            game.RouteSprint=false;

            Vector3 Planar(Vector3 vector)=>Vector3.ProjectOnPlane(vector,Vector3.up);
            float Travel(Vector3 from)=>Planar(game.Player.position-from).magnitude;
            Vector2 SteerAway(int cell)
            {
                var away=Planar(game.Player.position-HarborWorld.Center(cell)).normalized;
                return new Vector2(Vector3.Dot(away,Planar(camera.transform.right).normalized),
                    Vector3.Dot(away,Planar(camera.transform.forward).normalized));
            }
            void Aim(int cell,Vector3 offset)
            {
                var crown=HarborWorld.Center(cell);
                game.Warp(crown+offset);
                game.Player.rotation=Quaternion.LookRotation(Planar(crown-game.Player.position));
            }
            void CheckPrompt(string text)
            {
                var prompt=FieldWidget("Action prompt");
                Need(prompt.gameObject.activeInHierarchy && prompt.GetComponentInChildren<Text>().text==text,
                    "wrong field action for the current target: "+text);
            }
            IEnumerator Await(Func<bool> predicate,string reason)
            {
                for(int frame=0;frame<150 && !predicate();frame++)yield return rendered;
                Need(predicate(),reason);
            }

            try
            {
                yield return rendered;
                Need(Screen.width==1600 && Screen.height==900,"harvest focus study requires a 1600x900 player");
                Need(game.IsMarketSlice && field.Ripe(field.plots[first]) && field.Ripe(field.plots[second])
                    && field.Ripe(field.plots[pumpkin]),"the market morning fixture has changed");
                game.SelectTool(GardenTool.Water);
                var radishes=field.Item("radish");
                var original=game.World.PlantAt(first);
                var originalPosition=original.position;
                Need(radishes.produce==0,"the market scene started with produce");

                Aim(first,new Vector3(-1.46f,0,-.54f));
                var walkStart=game.Player.position;
                Need(game.Interact() && game.World.PlantAt(first)==game.RootPullPlant,
                    "the approach did not start through the E action");
                yield return Await(()=>Travel(walkStart)>.035f && game.RootPullProgress==0,
                    "the farmer did not start stepping towards the root");
                var turnPoint=game.Player.position;
                var away=Planar(turnPoint-HarborWorld.Center(first)).normalized;
                game.RouteInput=SteerAway(first);
                yield return rendered;
                Need(!game.Working && !game.RootPullPlant && radishes.produce==0
                    && game.World.PlantAt(first)==original && original.position==originalPosition
                    && field.Ripe(field.plots[first]) && Vector3.Dot(Planar(game.Player.position-turnPoint),away)>.01f,
                    "backing away during the approach did not release the motor and preserve the root");
                game.RouteInput=Vector2.zero;

                Aim(first,new Vector3(-.70f,0,-.16f));
                for(int frame=0;frame<3;frame++)
                {
                    testPointer.position=camera.WorldToScreenPoint(HarborWorld.Center(second));
                    yield return rendered;
                }
                CheckPrompt("E  拔小萝卜");
                Need(game.World.HandHarvestTarget==first && game.World.ToolTarget==second &&
                    game.FacingHarvestCell()==first && game.Tool==GardenTool.Water,
                    "hand harvest and the watering cursor did not keep separate targets");
                var handMarker=game.transform.Find("Hand harvest target");
                Need(handMarker && handMarker.gameObject.activeInHierarchy
                    && handMarker.GetComponent<MeshRenderer>().isVisible
                    && Planar(handMarker.position-HarborWorld.Center(first)).magnitude<.01f,
                    "the hand target did not render on the chosen root");
                yield return Picture("77-HarvestFocus");

                radishes.produce=FarmState.StackLimit;
                try
                {
                    yield return rendered;
                    CheckPrompt("篮子满了，先去卖些菜");
                    Need(game.World.HandHarvestTarget==-1 && game.World.ToolTarget==second && !game.Interact()
                        && !game.Working && field.Ripe(field.plots[first]),"a full basket still offered or started a harvest");
                }
                finally { radishes.produce=0; }
                yield return rendered;

                Need(game.Interact() && game.RootPullPlant==original,"the named hand action picked the pointer cell");
                yield return Await(()=>game.RootPullProgress>=.44f,"the first pull did not reach the lifting pose");
                var plantedFeet=game.Player.position;
                game.RouteInput=SteerAway(first);
                for(int frame=0;frame<2;frame++)
                {
                    yield return rendered;
                    Need(game.RootPullProgress>=.44f && game.RootPullProgress<.81f &&
                        game.RootPullPlant==original && radishes.produce==0 && Travel(plantedFeet)<.01f,
                        "movement pulled the motor away before the root reached the basket");
                }
                game.RouteInput=Vector2.zero;
                yield return Await(()=>!game.Working,"the first root pull did not finish");
                Need(radishes.produce==1 && string.IsNullOrEmpty(field.plots[first].crop)
                    && field.Ripe(field.plots[second]) && !field.plots[second].wet && game.Tool==GardenTool.Water,
                    "the hand action changed the held tool or the other root");
                Need(game.FacingHarvestCell()==second && game.World.HandHarvestTarget==second,
                    "the torso's pulling pose rotated the aim away from the next root");

                var aim=game.Player.rotation;
                game.Player.rotation=aim*Quaternion.Euler(0,-29,0);
                int legacyNext=game.FacingHarvestCell();
                game.Player.rotation=aim;
                Need(legacyNext!=second,"the old motor yaw no longer reproduces loss of the next target");

                Need(game.Interact(),"the second root could not be gathered without re-aiming");
                yield return Await(()=>radishes.produce==2,"the second root never reached the basket");
                float packedPhase=game.RootPullProgress;
                Need(game.Working && packedPhase>=.81f && packedPhase<1 && string.IsNullOrEmpty(field.plots[second].crop),
                    "the second harvest did not expose a recovery frame after packing");
                var packedAt=game.Player.position;
                game.RouteInput=SteerAway(second);
                int earlyFrames=0;
                for(;earlyFrames<2 && game.Working;earlyFrames++)yield return rendered;
                float earlyTravel=Travel(packedAt);
                Need(!game.Working && !game.RootPullPlant && earlyTravel>.01f && radishes.produce==2,
                    "movement did not start promptly after the root entered the basket");
                game.RouteInput=Vector2.zero;

                Aim(pumpkin,Vector3.back*.76f);
                testPointer.position=new Vector2(-200,-200);
                yield return rendered;
                CheckPrompt("E  采南瓜");
                Need(game.World.HandHarvestTarget==pumpkin && game.Interact(),"a non-root crop did not use the same hand target");
                yield return Await(()=>field.Item("pumpkin").produce==1,"the pumpkin never reached the basket");
                var pumpkinAt=game.Player.position;
                Need(game.Working,"the pumpkin did not expose a recovery frame after packing");
                game.RouteInput=SteerAway(pumpkin);
                yield return rendered;
                Need(!game.Working && Travel(pumpkinAt)>.01f && field.Item("pumpkin").produce==1,
                    "movement is blocked during recovery on a non-root crop");
                game.RouteInput=Vector2.zero;

                game.Reload();
                Need(game.State.Item("radish").produce==2 && game.State.Item("pumpkin").produce==1 &&
                    string.IsNullOrEmpty(game.State.plots[second].crop) && !game.RootPullPlant,
                    "breaking recovery left an unsaved crop or repeated the reward");

                Debug.Log(FormattableString.Invariant($"SPROUT_HARVEST_FOCUS hand={first} tool={second} next={second} legacyNext={legacyNext} named=true fullBlocked=true cancelPaid=0 commitment=true packedPhase={packedPhase:F3} earlyMoveFrames={earlyFrames} earlyMoveM={earlyTravel:F3} roots=2 pumpkin=true reload=true screen={Screen.width}x{Screen.height}"));
            }
            finally
            {
                game.RouteInput=oldRoute;
                game.RouteSprint=oldSprint;
                module.inputOverride=oldInput;
                Destroy(testPointer);
                testPointer=null;
                game.SelectTool(oldTool);
            }
        }
    }
}
