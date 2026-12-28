using System;
using System.Collections;
using UnityEngine;
using UnityEngine.EventSystems;

namespace SproutHarbor
{
    public sealed partial class HarborShowcase
    {
        IEnumerator CheckTakeover(string mode)
        {
            Require(Screen.width==1600 && Screen.height==900,"use 1600x900 for the takeover check");
            if(mode=="return")
            {
                yield return CheckOrchardReturn();
                yield break;
            }

            Require(mode=="camera","use return or camera for the takeover check");
            yield return CheckKitchenTakeover();
        }

        IEnumerator CheckOrchardReturn()
        {
            var orchard=game.World.FruitTreeTransform("south-bank");
            game.Warp(orchard.position+new Vector3(-.84f,0,.60f));
            var subject=(orchard.position+game.Player.position)*.5f+Vector3.up*1.14f;
            Shot(subject,new(-.20f,.82f,-1f),1.92f);
            SettleShot();
            game.OpenFieldPanel(ScreenPanel.Bag);
            yield return null;
            game.Hud.Close();

            var origin=game.Player.position;
            var target=new Vector3(game.World.OrderBoardPosition.x-.88f,0,-4.25f);
            var axis=Vector3.ProjectOnPlane(target-origin,Vector3.up).normalized;
            var walk=Walk(target,sprint:true,maxSeconds:2.8);
            float drift=0f, turn=0f, injectedAt=0f;
            bool opened=false;
            double started=Elapsed;
            while(walk.MoveNext())
            {
                var delta=Vector3.ProjectOnPlane(game.Player.position-origin,Vector3.up);
                drift=Mathf.Max(drift,Vector3.Cross(delta,axis).magnitude);
                if(injectedAt==0f && delta.magnitude>=.72f)
                {
                    injectedAt=delta.magnitude;
                    opened=game.TryOpenBagFromKey(true);
                    Require(!opened && game.Hud.Panel==ScreenPanel.None,"B opened the bag during playback");
                    var before=eye.transform.rotation;
                    Shot(subject,new(1f,.60f,.48f),1.92f);
                    SettleShot();
                    turn=Quaternion.Angle(before,eye.transform.rotation);
                }
                yield return walk.Current;
            }
            Require(injectedAt>0f && turn>70f && drift<.09f,"the route deviated when the camera turned");
            Debug.Log(FormattableString.Invariant($"SPROUT_HANDOFF_RETURN_VERIFIED bagOpened={opened} injectedAtM={injectedAt:F3} cameraTurnDeg={turn:F2} driftM={drift:F4} elapsed={Elapsed-started:F3}"));
        }

        IEnumerator CheckKitchenTakeover()
        {
            game.Warp(game.World.Kitchen+Vector3.back*.99f);
            game.World.SetZoom(PlayZoom);
            game.World.Frame(game.Player.position,true);
            var playPosition=eye.transform.position;
            var playRotation=eye.transform.rotation;
            int day=game.State.day, coins=game.State.coins;
            var playerPosition=game.Player.position;
            Interact(ScreenPanel.Kitchen);
            game.Hud.SetTakeoverHint(true);
            Shot(game.World.Kitchen+new Vector3(.05f,.86f,-.37f),new(1f,.56f,-.67f),1.56f);
            SettleShot();

            var close=GameObject.Find("Close");
            Require(close,"missing the kitchen close button");
            int releases=0;
            var events=close.AddComponent<EventTrigger>();
            var release=new EventTrigger.Entry { eventID=EventTriggerType.PointerUp };
            release.callback.AddListener(_=>releases++);
            events.triggers.Add(release);
            Canvas.ForceUpdateCanvases();
            var rect=(RectTransform)close.transform;
            var center=RectTransformUtility.WorldToScreenPoint(null,rect.TransformPoint(rect.rect.center));
            pointer.position=center;
            pointer.Hold();
            yield return null;
            yield return rendered;
            Require(EventSystem.current.currentSelectedGameObject==close,"the scripted mouse did not press the kitchen button");
            yield return Still("Takeover-Before");

            var before=eye.transform.position;
            var rotation=eye.transform.rotation;
            float size=eye.orthographicSize;
            double started=Time.unscaledTimeAsDouble;
            TakeOver();
            float jump=Vector3.Distance(before,eye.transform.position);
            float turn=Quaternion.Angle(rotation,eye.transform.rotation);
            float sizeJump=Mathf.Abs(size-eye.orthographicSize);
            Require(jump<.001f && turn<.05f && sizeJump<.001f && !game.ShowcaseOwnsInput,
                "the first takeover frame jumped or retained scripted control");

            // Emulate a released live button at the same coordinates without a new press.
            var live=gameObject.AddComponent<HarborStudyPointer>();
            live.position=center;
            live.Release();
            module.inputOverride=live;
            try
            {
                while(Time.unscaledTimeAsDouble-started<.16)yield return null;
                yield return rendered;
                Require(game.Hud.Panel==ScreenPanel.Kitchen,"an old mouse press closed the kitchen after the takeover");
                Require(releases==1,"the old button was not released exactly once");
                float middle=Vector3.Distance(before,eye.transform.position);
                Require(middle>.3f && eye.orthographicSize>size && eye.orthographicSize<PlayZoom,"the camera skipped the blend");
                yield return Still("Takeover-Blend");

                while(Time.unscaledTimeAsDouble-started<HarborWorld.ShowcaseBlendSeconds+.06)yield return null;
                yield return rendered;
                float end=Vector3.Distance(playPosition,eye.transform.position);
                Require(end<.08f && Quaternion.Angle(playRotation,eye.transform.rotation)<.08f
                    && Mathf.Abs(eye.orthographicSize-PlayZoom)<.001f,"the camera did not settle at the playable framing");
                Require(game.State.day==day && game.State.coins==coins
                    && Vector3.Distance(playerPosition,game.Player.position)<.01f,"takeover modified the farm");
                yield return Still("Takeover-After");

                live.Click();
                yield return null;
                yield return null;
                yield return rendered;
                Require(game.Hud.Panel==ScreenPanel.None,"the first new player click could not close the kitchen");
                Require(game.TryOpenBagFromKey(true) && game.Hud.Panel==ScreenPanel.Bag,"B did not reopen the bag after the takeover");
                game.Hud.Close();
                game.Step(Vector2.right,false,.07f);
                float moved=Vector3.Distance(playerPosition,game.Player.position);
                Require(moved>.1f,"the player could not move after the takeover");
                Debug.Log(FormattableString.Invariant($"SPROUT_HANDOFF_CAMERA_VERIFIED instantJumpM={jump:F4} instantTurnDeg={turn:F3} instantZoom={sizeJump:F4} blendM={middle:F3} endGapM={end:F4} oldPressCancelled=True oldPressReleased=True liveClick=True liveMoveM={moved:F3} farmPreserved=True"));
            }
            finally
            {
                module.inputOverride=previousInput;
                Destroy(live);
            }
        }
    }
}
