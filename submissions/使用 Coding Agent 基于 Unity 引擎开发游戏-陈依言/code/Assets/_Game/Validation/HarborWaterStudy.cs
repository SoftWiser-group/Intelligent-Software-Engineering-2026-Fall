using System;
using System.Collections;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    // Measures the two independently authored glint functions through the same river draw.
    public sealed class HarborWaterStudy : MonoBehaviour
    {
        const int Pairs=6, Samples=48;
        Material river;
        Camera view;
        string output;
        double average;
        double gpuAverage;
        int gpuSamples;
        readonly FrameTiming[] timing = new FrameTiming[1];
        static readonly int Clock=Shader.PropertyToID("_HarborStudyClock"), Mask=Shader.PropertyToID("_HarborHideGlints");
        readonly WaitForEndOfFrame eof=new();
        IEnumerator Start()
        {
            var game=GetComponent<HarborGame>();
            game.enabled=false;view=game.World.View;
            foreach(var c in FindObjectsByType<Canvas>(FindObjectsSortMode.None))c.enabled=false;
            river=GameObject.Find("River").GetComponent<Renderer>().material;
            output=HarborGame.Arg("-harbor-stills");
            Application.targetFrameRate=-1;QualitySettings.vSyncCount=0;Time.timeScale=0;HarborLighting.Apply(true);
            var urp=(UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline;
            Debug.Log($"HARBOR_WATER_DEVICE {SystemInfo.graphicsDeviceName} API={SystemInfo.graphicsDeviceType} output={Screen.width}x{Screen.height} scale={urp.renderScale} msaa={urp.msaaSampleCount} pairs={Pairs} frames={Samples}");
            if(!string.IsNullOrEmpty(output))Directory.CreateDirectory(output);
            for(int scene=0;scene<2;scene++){
                string id=scene==0?"Bank":"Wide";
                Vector3 target=scene==0?new(9.0f,0,1.1f):new(11f,0,1.1f);
                view.transform.SetPositionAndRotation(target+new Vector3(0,12,-15),Quaternion.LookRotation(new Vector3(0,-12,15)));
                view.orthographicSize=scene==0?3.65f:11.5f;
                if(!string.IsNullOrEmpty(output))
                {
                    Vector3 fixedPosition=view.transform.position;
                    float halfPixel=view.orthographicSize/Screen.height;
                    foreach(string kind in new[]{"MaskOff","Dialogue","Spec"})
                    {
                        Set(kind=="Dialogue");
                        Shader.SetGlobalFloat(Mask,kind=="MaskOff"?1:0);
                        for(int pose=0;pose<(kind=="MaskOff"?1:3);pose++)
                        {
                            view.transform.position=fixedPosition+(pose==2?view.transform.right*halfPixel:Vector3.zero);
                            Shader.SetGlobalFloat(Clock,2.25f+(pose==1?1f/30f:0));
                            for(int frame=0;frame<8;frame++)yield return null;
                            yield return eof;
                            var tex=ScreenCapture.CaptureScreenshotAsTexture();
                            File.WriteAllBytes(Path.Combine(output,$"{id}-{kind}-{pose}.png"),tex.EncodeToPNG());
                            Destroy(tex);
                        }
                    }
                    view.transform.position=fixedPosition;
                }
                Shader.SetGlobalFloat(Mask,0);
                var deltas=new double[Pairs];
                for(int pair=0;pair<Pairs;pair++){
                    bool firstDialogue=pair%2==0;yield return Block(firstDialogue);double first=average, firstGpu=gpuAverage;
                    int firstCount=gpuSamples;
                    yield return Block(!firstDialogue);double second=average;
                    double dialog=firstDialogue?first:second,spec=firstDialogue?second:first;
                    deltas[pair]=spec-dialog;
                    double dialogueGpu=firstDialogue?firstGpu:gpuAverage, specGpu=firstDialogue?gpuAverage:firstGpu;
                    Debug.Log(FormattableString.Invariant($"HARBOR_WATER_GPU view={id} pair={pair+1} dialogue={dialogueGpu:F4} spec={specGpu:F4} nFirst={firstCount} nSecond={gpuSamples}"));
                    Debug.Log(FormattableString.Invariant($"HARBOR_WATER_PAIR view={id} pair={pair+1} firstDialogue={firstDialogue} dialogue={dialog:F4} spec={spec:F4} delta={deltas[pair]:F4}"));
                }
                Array.Sort(deltas);
                Debug.Log(FormattableString.Invariant($"HARBOR_WATER_SUMMARY view={id} median={(deltas[2]+deltas[3])*.5:F4} min={deltas[0]:F4} max={deltas[5]:F4}"));
            }
            Shader.SetGlobalFloat(Clock,0);Shader.SetGlobalFloat(Mask,0);Time.timeScale=1;
            Debug.Log("HARBOR_WATER_STUDY_COMPLETE");Application.Quit(0);
        }
        void Set(bool dialogue){if(dialogue)river.EnableKeyword("HARBOR_DIALOGUE");else river.DisableKeyword("HARBOR_DIALOGUE");}
        IEnumerator Block(bool dialogue){
            Set(dialogue);
            for(int i=0;i<14;i++){FrameTimingManager.CaptureFrameTimings();yield return null;}
            double gpuTotal=0;
            gpuSamples=0;
            ulong lastTimestamp=0;
            double start=Time.realtimeSinceStartupAsDouble;
            for(int i=0;i<Samples;i++)
            {
                Shader.SetGlobalFloat(Clock,2.25f+i/60f);
                FrameTimingManager.CaptureFrameTimings();
                yield return null;
                if(FrameTimingManager.GetLatestTimings(1,timing)==0)continue;
                var frame=timing[0];
                if(frame.gpuFrameTime<=0 || frame.frameStartTimestamp==lastTimestamp)continue;
                lastTimestamp=frame.frameStartTimestamp;
                gpuTotal+=frame.gpuFrameTime;
                gpuSamples++;
            }
            gpuAverage=gpuSamples>0?gpuTotal/gpuSamples:0;
            average=1000.0*(Time.realtimeSinceStartupAsDouble-start)/Samples;
        }
    }
}