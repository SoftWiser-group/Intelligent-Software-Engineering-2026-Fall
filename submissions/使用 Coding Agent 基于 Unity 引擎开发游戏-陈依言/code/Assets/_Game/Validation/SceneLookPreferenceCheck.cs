using System;
using UnityEngine;

namespace SproutHarbor
{
    internal static class SceneLookPreferenceCheck
    {
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Verify()
        {
            string phase=HarborGame.Arg("-harbor-look-pref-check");
            if(phase==null)return;
            string session=HarborGame.Arg("-harbor-look-pref");
            try
            {
                if(!Guid.TryParseExact(session,"N",out _))throw new ArgumentException("Expected unique validation preference key");
                var game=UnityEngine.Object.FindFirstObjectByType<HarborGame>();
                string key="harbor.test-look."+session;
                string saved=Environment.GetEnvironmentVariable("HARBOR_CHECK_SAVED_LOOK")??"endfield";
                string preview=saved=="storybook"?"endfield":"storybook";
                if(phase=="write")
                {
                    if(HarborSceneLooks.Current.id!="storybook" || !game.SelectSceneLook(saved))throw new InvalidOperationException("Default or selection mismatch");
                    if(!game.SelectSceneLook(preview,false) || HarborSceneLooks.Current.id!=preview || PlayerPrefs.GetString(key)!=saved)throw new InvalidOperationException("Transient preview persisted");
                }
                else if(phase=="read")
                {
                    if(HarborSceneLooks.Current.id!=saved)throw new InvalidOperationException("Saved look did not survive restart");
                    if(game.SelectSceneLook("missing-look") || HarborSceneLooks.Current.id!=saved)throw new InvalidOperationException("Invalid selection changed style");
                    PlayerPrefs.DeleteKey(key);PlayerPrefs.Save();
                }
                else throw new ArgumentException("Unknown preference phase");
                Debug.Log($"SPROUT_LOOK_PREF_PASS {phase} look={saved}");Application.Quit(0);
            }
            catch(Exception error){Debug.LogError("SPROUT_LOOK_PREF_FAIL "+error);Application.Quit(1);}
        }
    }
}
