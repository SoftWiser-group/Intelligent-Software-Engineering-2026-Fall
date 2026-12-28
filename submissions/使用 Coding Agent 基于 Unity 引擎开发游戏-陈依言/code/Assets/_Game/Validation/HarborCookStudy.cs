using System;
using System.Collections;
using System.IO;
using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    [DefaultExecutionOrder(1000)]
    internal sealed class HarborCookStudy : MonoBehaviour
    {
        HarborGame game;
        string path;

        IEnumerator Start()
        {
            var run=Check();
            while(true)
            {
                bool more;
                try { more=run.MoveNext(); }
                catch(Exception error)
                {
                    Debug.LogException(error);
                    Application.Quit(2);
                    yield break;
                }
                if(!more)break;
                yield return run.Current;
            }
            Debug.Log($"SPROUT_COOK_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
            Application.Quit(0);
        }

        IEnumerator Check()
        {
            game=GetComponent<HarborGame>();
            Need(game.IsMarketSlice && Screen.width==1600 && Screen.height==900,"Use the 1600x900 market slice");
            path=HarborGame.Arg("-harbor-stills");
            var world=game.World;
            var motion=world.CookMotion;
            var farm=game.State;
            var stand=world.Kitchen+Vector3.back*.99f;
            game.RouteInput=Vector2.zero;
            game.Warp(stand);
            game.Player.rotation=Quaternion.LookRotation(Vector3.ProjectOnPlane(motion.Pot-game.Player.position,Vector3.up));
            farm.Item("radish").produce=2;
            game.Save();

            yield return new WaitForEndOfFrame();
            SaveStill("Cook-Idle");
            CookThroughMenu("萝卜清汤");
            Need(farm.DishCount("radish_soup")==1 && farm.Item("radish").produce==0,"Cook did not atomically consume the ingredients");
            Need(!world.Serving.gameObject.activeSelf,"The finished bowl appeared before cooking");
            while(game.CookingSeconds<.48f)yield return null;
            yield return new WaitForEndOfFrame();
            float hold=Vector3.Distance(game.CookingHand,motion.Grip);
            float scoop=Vector3.Distance(motion.Scoop,motion.Target);
            float rim=RimClearance(motion);
            Need(motion.Held && hold<.005f && scoop<.060f && rim>.018f,
                FormattableString.Invariant($"The ladle missed the hand, soup or rim: hand={hold:F4}, scoop={scoop:F4}, rim={rim:F4}"));
            SaveStill("Cook-Stir");
            var firstTarget=motion.Target;
            while(game.CookingSeconds<.69f)yield return null;
            yield return new WaitForEndOfFrame();
            Need(Vector3.Distance(firstTarget,motion.Target)>.042f && RimClearance(motion)>.018f,
                "The scoop did not move through the pot and clear the rim");
            while(game.CookingSeconds<1.32f)yield return null;
            yield return new WaitForEndOfFrame();
            Need(!motion.Held && world.Serving.gameObject.activeSelf && world.Serving.name=="SoupBowl","The soup never reached the serving spot");
            SaveStill("Cook-Served");

            farm.Item("mandarin").produce=4;
            CookThroughMenu("蜜橘果酱");
            while(game.CookingSeconds<.36f)yield return null;
            Need(motion.Held,"The second recipe did not start");
            game.RouteInput=Vector2.down;
            while(motion.Held && game.CookingSeconds<.90f)yield return null;
            game.RouteInput=Vector2.zero;
            Need(!motion.Held && game.CookingSeconds<.96f && Vector3.Distance(game.Player.position,stand)>.10f,
                "Walking did not release the ladle");
            game.Reload();
            Need(game.State.Item("mandarin").produce==2 && game.State.DishCount("mandarin_jam")==1
                && game.State.DishCount("radish_soup")==1,"Reloading during presentation changed the paid recipes");
            while(game.CookingSeconds<1.32f)yield return null;
            yield return new WaitForEndOfFrame();
            Need(!motion.Held && world.Serving.gameObject.activeSelf && world.Serving.name=="MandarinJamJar","The second recipe left the wrong plate");

            Debug.Log(FormattableString.Invariant($"SPROUT_COOK_STUDY handGapM={hold:F4} scoopGapM={scoop:F4} rimClearanceM={rim:F4} plateAfter={HarborCookMotion.PlateAt:F2} moved=true reload=true soup=1 jam=1 screen={Screen.width}x{Screen.height}"));
        }

        void CookThroughMenu(string recipeName)
        {
            Need(game.Interact() && game.Hud.Panel==ScreenPanel.Kitchen,"Could not open the kitchen");
            var button=GameObject.Find("烹饪"+recipeName)?.GetComponent<Button>();
            Need(button && button.interactable,"Recipe action is missing: "+recipeName);
            button.onClick.Invoke();
            game.Hud.Close();
        }

        void LateUpdate()
        {
            if(!game)return;
            var eye=game.World.View;
            var focus=game.World.Kitchen+new Vector3(.05f,.86f,-.37f);
            var offset=new Vector3(1f,.56f,-.67f).normalized;
            eye.transform.SetPositionAndRotation(focus+offset*8f,Quaternion.LookRotation(-offset));
            eye.orthographicSize=1.56f;
        }

        void SaveStill(string name)
        {
            if(string.IsNullOrEmpty(path))return;
            Directory.CreateDirectory(path);
            var picture=ScreenCapture.CaptureScreenshotAsTexture();
            try { File.WriteAllBytes(Path.Combine(path,name+".jpg"),picture.EncodeToJPG(93)); }
            finally { Destroy(picture); }
        }

        // Intersect the ladle shaft with the cylinder at the stockpot's outer lip.
        internal static float RimClearance(HarborCookMotion motion)
        {
            var grip=motion.Grip-motion.Pot;
            var scoop=motion.Scoop-motion.Pot;
            var from=new Vector2(grip.x,grip.z);
            var along=new Vector2(scoop.x-grip.x,scoop.z-grip.z);
            float length2=along.sqrMagnitude;
            float dot=Vector2.Dot(from,along);
            float radius2=.244f*.244f;
            float discriminant=dot*dot-length2*(from.sqrMagnitude-radius2);
            if(discriminant<0 || length2<.0001f)return float.NaN;
            float entry=(-dot-Mathf.Sqrt(discriminant))/length2;
            return entry is >=0 and <=1 ? Mathf.Lerp(grip.y,scoop.y,entry)-.027f : float.NaN;
        }

        static void Need(bool condition,string message)
        {
            if(!condition)throw new InvalidOperationException(message);
        }
    }
}
