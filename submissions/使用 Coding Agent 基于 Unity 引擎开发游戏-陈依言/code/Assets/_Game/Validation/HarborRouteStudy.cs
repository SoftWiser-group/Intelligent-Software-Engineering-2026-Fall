using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    internal static class HarborRouteStudy
    {
        static readonly Vector3[] Waypoints = {
            new(-2.49f,0,-2.82f), new(.35f,0,-.63f), new(3.53f,0,.86f),
            new(3.60f,0,-1.79f), new(.12f,0,-2.84f), new(-2.49f,0,-2.82f)
        };

        public static IEnumerator Measure(HarborGame game)
        {
            // The route runs after the real cooking journey, in its isolated validation save.
            for(int i=0;i<game.State.plots.Length;i++)
            {
                var plot=game.State.plots[i];
                // Keep the original benchmark workload when new crops are added to the shop.
                var crop = game.State.Definition(i % 2 == 0 ? "radish" : "pumpkin");
                plot.tilled=true;
                plot.plantRegrowing = false;
                plot.crop=crop.id;
                plot.nights=crop.nights;
                plot.wet=i%3==0;
            }
            game.World.Refresh(game.State);
            HarborLighting.Apply(true);
            game.World.Zoom(-100f);
            Time.captureDeltaTime=0;
            Application.targetFrameRate=-1;
            QualitySettings.vSyncCount=0;
            game.Warp(Waypoints[0]);
            var samples=new List<double>(6000);
            int missed=0;
            for(int lap=0;lap<3;lap++)
            {
                for(int point=1;point<Waypoints.Length;point++)
                {
                    double started=Time.realtimeSinceStartupAsDouble;
                    while(true)
                    {
                        Vector3 offset=Waypoints[point]-game.Player.position;
                        offset.y=0;
                        if(offset.sqrMagnitude<.035f)break;
                        if(Time.realtimeSinceStartupAsDouble-started>12)throw new InvalidOperationException("Walk route obstructed at "+point);
                        Vector3 forward=Vector3.ProjectOnPlane(game.World.View.transform.forward,Vector3.up).normalized;
                        Vector3 right=Vector3.Cross(Vector3.up,forward);
                        game.RouteInput=new Vector2(Vector3.Dot(offset.normalized,right),Vector3.Dot(offset.normalized,forward));
                        double startOfFrame=Time.realtimeSinceStartupAsDouble;
                        yield return null;
                        double frameMs=(Time.realtimeSinceStartupAsDouble-startOfFrame)*1000;
                        if(lap==0)continue;
                        samples.Add(frameMs);
                        if(frameMs>1000.0/60)missed++;
                    }
                }
            }
            game.RouteInput=null;
            samples.Sort();
            double p50=samples[(int)Math.Ceiling(samples.Count*.50)-1];
            double p95=samples[(int)Math.Ceiling(samples.Count*.95)-1];
            double p99=samples[(int)Math.Ceiling(samples.Count*.99)-1];
            Debug.Log(FormattableString.Invariant($"SPROUT_WALK_STUDY frames={samples.Count} over60budget={missed} p50={p50:F3} p95={p95:F3} p99={p99:F3} device={SystemInfo.graphicsDeviceName} output={Screen.width}x{Screen.height} maturePlots={game.State.plots.Length} warmupLaps=1 measuredLaps=2 zoom={game.World.View.orthographicSize:F1} painted={HarborLighting.Stylized} uncapped=true"));
        }
    }
}
