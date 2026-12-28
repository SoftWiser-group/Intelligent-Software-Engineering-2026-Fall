using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using UnityEngine;
using UnityEngine.UI;
using Clock = System.Diagnostics.Stopwatch;

namespace SproutHarbor
{
    public sealed class WeatherProbe : MonoBehaviour
    {
        static readonly Vector3 FarmView = new(-1.15f, 0, -3f);
        static readonly string[] Looks = { "storybook", "endfield", "genshin" };
        static readonly UTF8Encoding Utf8 = new(false);
        static readonly CultureInfo Inv = CultureInfo.InvariantCulture;
        const int OldCrop = 15;
        static string bootError;
        static bool Enabled => HarborGame.Flag("-weather-compare");
        static bool Fresh => HarborGame.Flag("-weather-fresh");

        [Serializable] sealed class Legacy
        {
            public int version = 1, day = 1, coins = 37;
            public Plot[] plots;
            public Stock[] stock;
            public Vector3 playerPosition = FarmView;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void SeedLegacySave()
        {
            if (!Enabled) return;
            try
            {
                string path = HarborGame.Arg("-harbor-save");
                string output = HarborGame.Arg("-weather-out");
                if (string.IsNullOrWhiteSpace(path) || string.IsNullOrWhiteSpace(output))
                    throw new ArgumentException("Pass -weather-out <new-dir> -harbor-save <new-isolated-file>.");
                path = Path.GetFullPath(path);
                string original = Path.GetFullPath(Path.Combine(Application.persistentDataPath, "farm.json"));
                if (string.Equals(path, original, StringComparison.OrdinalIgnoreCase) ||
                    File.Exists(path) || File.Exists(path+".bak"))
                    throw new IOException("Use a fresh save path for each independent run: " + path);
                Directory.CreateDirectory(output);
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                // In fresh mode the product takes its own normal missing-file initialization path.
                if (Fresh) return;
                var old = new Legacy {
                    plots = Enumerable.Range(0,16).Select(_ => new Plot()).ToArray(),
                    stock = new[] { new Stock { id="radish", seeds=6, produce=2 } }
                };
                old.plots[OldCrop] = new Plot { tilled=true, crop="radish", nights=1 };
                string json = JsonUtility.ToJson(old, true);
                File.WriteAllText(path, json, Utf8);
                File.WriteAllText(Path.Combine(output, "legacy-input.json"), json, Utf8);
            }
            catch (Exception e) { bootError = e.ToString(); }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Launch()
        {
            if (!Enabled) return;
            var game = FindFirstObjectByType<HarborGame>();
            if (game) game.gameObject.AddComponent<WeatherProbe>();
            else { Debug.LogError("WEATHER_PROBE could not find the farm"); Application.Quit(2); }
        }

        [Serializable] sealed class Readback
        {
            public int day, coins, seeds, produce, aNights, bNights, legacyNights;
            public bool aWet, bWet, aTilled, bTilled, legacyTilled, legacyWet;
            public string aCrop, bCrop, legacyCrop, allPlots, stock;
        }
        [Serializable] sealed class UIRead
        {
            public string[] labels, icons;
            public string wording, kind;
        }
        [Serializable] sealed class WorldRead
        {
            public string sky, ambient, directLight, fogColor, camera, forward;
            public bool fog;
            public float lightIntensity, shadowStrength, ortho;
            public string[] particleSystems, weatherRenderers;
        }
        [Serializable] sealed class DayRead
        {
            public int day, hoedToday = -1;
            public string newTilledWet = "untested";
            public bool unwateredBObservablyWet, identicalFarmReload, identicalHudWeatherReload;
            public string priorForecast = "", forecastAgreement = "unavailable", overnightNote = "";
            public Readback before, after;
            public UIRead hud, hudAfterReload, home;
            public WorldRead worldBeforeReload, worldAfterReload;
        }
        [Serializable] sealed class Shot
        {
            public string file, look, hudWeather;
            public int day, width, height;
            public WorldRead world;
        }
        [Serializable] sealed class Timing
        {
            public string look, kind;
            public int day, realIntervals, uniqueUnityCpuSamples;
            public double wallP50Ms, wallP95Ms;
            public string cpuP50Ms, cpuP95Ms;
        }
        [Serializable] sealed class ShipmentState
        {
            public int day, coins, bagRadishes, boxedRadishes, boxValue, lastSettledDay;
            public string cropOnPlot;
            public int growthNights;
        }
        [Serializable] sealed class ShipmentTrial
        {
            public string status="pending", failure="";
            public int plot, cropUnitPrice, extraGrowingNights;
            public bool picked, deposited, queuedAfterReload, paidOnce, paymentSurvivesReload, noSecondPayment;
            public ShipmentState beforePick, afterPick, afterDeposit, afterQueueReload,
                afterFirstRest, afterPaidReload, afterSecondRest, afterSecondReload;
        }
        [Serializable] sealed class Report
        {
            public string status, unity, device;
            public int width, height;
            public string mode;
            public bool legacyInputRetained, newGameDefaultsMatched;
            public Readback initialFarm;
            public ShipmentTrial shippingRegression = new();
            public Readback legacyLoaded, day1BeforeHandWater, day1AfterHandWater;
            public List<DayRead> days = new();
            public List<Shot> shots = new();
            public List<Timing> timings = new();
        }

        HarborGame game;
        string output;
        readonly Report report = new();
        readonly HashSet<string> captured = new();
        readonly StringBuilder dailyCsv = new("day,hud_weather,hud_raw,prior_forecast,prior_matches_today,home_forecast,home_raw,A_wet,A_nights,B_wet_never_handwatered,B_nights,new_ground_index,new_ground_wet,coins,old_crop,old_nights,reload_farm_equal,reload_hud_weather_equal,wet_after_reload_A,wet_after_reload_B\n");
        readonly StringBuilder frameCsv = new("day,weather,look,ordinal,frame,real_interval_ms,unity_cpu_frame_ms,unity_frame_start_timestamp\n");

        IEnumerator Start()
        {
            output = HarborGame.Arg("-weather-out");
            var stack = new Stack<IEnumerator>();
            stack.Push(Run());
            while (stack.Count > 0)
            {
                object current = null;
                Exception failure = null;
                try
                {
                    var top = stack.Peek();
                    if (!top.MoveNext()) { stack.Pop(); (top as IDisposable)?.Dispose(); continue; }
                    current = top.Current;
                    if (current is IEnumerator child) { stack.Push(child); continue; }
                }
                catch (Exception e) { failure = e; }
                if (failure != null)
                {
                    report.status = "ERROR: " + failure;
                    Debug.LogException(failure);
                    if (!string.IsNullOrEmpty(output) && Directory.Exists(output)) Flush();
                    Application.Quit(2);
                    yield break;
                }
                yield return current;
            }
            report.status = "complete";
            Flush();
            Debug.Log("WEATHER_PROBE_COMPLETE " + output);
            Application.Quit(0);
        }

        IEnumerator Run()
        {
            if (!string.IsNullOrEmpty(bootError)) throw new InvalidOperationException(bootError);
            Directory.CreateDirectory(output);
            Application.runInBackground = true;
            Application.targetFrameRate = -1;
            QualitySettings.vSyncCount = 0;
            Time.captureDeltaTime = 0;
            game = GetComponent<HarborGame>();
            game.RouteInput = Vector2.zero;
            game.SelectSceneLook("storybook", false);
            yield return null;
            report.status = "running";
            report.unity = Application.unityVersion;
            report.device = SystemInfo.graphicsDeviceName + " / " + SystemInfo.graphicsDeviceType;
            report.width = Screen.width;
            report.height = Screen.height;
            report.mode = Fresh ? "fresh" : "legacy";
            var initial = report.initialFarm = Farm();
            if (Fresh)
                report.newGameDefaultsMatched = initial.day==1 && initial.coins==0 && initial.seeds==6 &&
                    initial.produce==0 && game.State.plots.All(p=>!p.tilled && string.IsNullOrEmpty(p.crop));
            else
            {
                report.legacyLoaded = initial;
                report.legacyInputRetained = initial.day==1 && initial.coins==37 &&
                    initial.legacyCrop=="radish" && initial.legacyNights==1 && initial.seeds==6 && initial.produce==2;
            }
            Flush();

            foreach (int index in new[]{0,1})
            {
                yield return Work(index, GardenTool.Hoe);
                yield return Work(index, GardenTool.Seed);
            }
            report.day1BeforeHandWater = Farm();
            yield return Work(0, GardenTool.Water);
            report.day1AfterHandWater = Farm();
            if (string.IsNullOrEmpty(report.day1AfterHandWater.aCrop) || string.IsNullOrEmpty(report.day1AfterHandWater.bCrop))
                throw new InvalidOperationException("Two initial crops did not plant.");
            int rainGroundChecks = 0;
            for (int visit=0;visit<22;visit++)
            {
                FrameFarm();
                yield return null;
                var day = new DayRead { day = game.State.day, hud = ReadUI(false) };
                if (day.day != visit+1) throw new InvalidOperationException("Unexpected day on the farm: " + day.day);
                day.unwateredBObservablyWet = game.State.plots[1].wet;
                string visualKey = day.hud.kind;
                if (visualKey=="unknown" && day.unwateredBObservablyWet) visualKey = "unlabelled-wet";
                if ((day.hud.kind=="rain" || day.unwateredBObservablyWet) && rainGroundChecks<3)
                {
                    int index=Array.FindIndex(game.State.plots,p=>!p.tilled);
                    if (index>=0)
                    {
                        day.hoedToday=index;
                        yield return Work(index,GardenTool.Hoe);
                        day.newTilledWet=game.State.plots[index].tilled ? game.State.plots[index].wet.ToString() : "hoe failed";
                        rainGroundChecks++;
                    }
                }
                FrameFarm();
                yield return null;
                if (captured.Add(visualKey))
                {
                    // Let field feedback expire and give the shipping weather time to settle before taking the still.
                    yield return new WaitForSecondsRealtime(2.0f);
                    bool allLooks=visualKey=="sun" || visualKey=="rain" || visualKey=="unlabelled-wet" || visit==0;
                    foreach (string look in allLooks ? Looks : new[]{"storybook"})
                    {
                        if (!game.SelectSceneLook(look,false)) throw new InvalidOperationException("Unavailable scene look: "+look);
                        yield return new WaitForSecondsRealtime(.35f);
                        yield return new WaitForEndOfFrame();
                        Capture(visualKey+(look=="storybook" ? "" : "-"+look)+".jpg", day.hud.kind);
                        if (allLooks) yield return Measure(day.day,visualKey,look);
                    }
                    game.SelectSceneLook("storybook",false);
                    yield return null;
                }
                day.hud=ReadUI(false);
                day.worldBeforeReload=World();
                day.before=Farm();
                // Rest and every successful tool action have already written the real save.
                // Calling Save here would mask a missing automatic write.
                game.Reload();
                FrameFarm();
                yield return null;
                day.hudAfterReload=ReadUI(false);
                day.worldAfterReload=World();
                day.after=Farm();
                day.identicalFarmReload = JsonUtility.ToJson(day.before)==JsonUtility.ToJson(day.after);
                day.identicalHudWeatherReload = day.hud.kind==day.hudAfterReload.kind && day.hud.wording==day.hudAfterReload.wording;
                if (report.days.Count>0)
                {
                    var yesterday=report.days[report.days.Count-1];
                    day.priorForecast=yesterday.home.kind;
                    if (day.priorForecast!="unknown" && day.hud.kind!="unknown")
                        day.forecastAgreement=(day.priorForecast==day.hud.kind).ToString();
                    day.overnightNote=$"prior wet A/B={yesterday.before.aWet}/{yesterday.before.bWet}; growth A/B={day.before.aNights-yesterday.before.aNights}/{day.before.bNights-yesterday.before.bNights}";
                }
                game.Warp(game.World.Door+Vector3.back*.6f);
                if (!game.Interact() || game.Hud.Panel!=ScreenPanel.Home)
                    throw new InvalidOperationException("Could not open home by interacting at the door.");
                yield return null;
                day.home=ReadUI(true);
                if (visit==0)
                {
                    yield return new WaitForEndOfFrame();
                    Capture("home.jpg",day.hud.kind);
                }
                report.days.Add(day);
                Csv(dailyCsv, day.day,day.hud.kind,day.hud.wording,day.priorForecast,day.forecastAgreement,
                    day.home.kind,day.home.wording,day.before.aWet,day.before.aNights,day.before.bWet,day.before.bNights,
                    day.hoedToday,day.newTilledWet,day.before.coins,day.before.legacyCrop,day.before.legacyNights,
                    day.identicalFarmReload,day.identicalHudWeatherReload,day.after.aWet,day.after.bWet);
                Flush();
                if (visit==21) break;
                game.Rest();
                if (game.State.day!=day.day+1) throw new InvalidOperationException("Rest did not advance the day.");
                yield return null;
            }
            // The longitudinal weather record stops at 22. Shipping operates on the same real farm afterwards.
            yield return CheckShipping();
        }

        IEnumerator CheckShipping()
        {
            var trial=report.shippingRegression;
            trial.status="running";
            var stack=new Stack<IEnumerator>();
            stack.Push(ShippingRoute(trial));
            while(stack.Count>0)
            {
                object current=null;
                try
                {
                    var top=stack.Peek();
                    if(!top.MoveNext()) { stack.Pop(); (top as IDisposable)?.Dispose(); continue; }
                    current=top.Current;
                    if(current is IEnumerator child) { stack.Push(child); continue; }
                }
                catch(Exception e)
                {
                    trial.failure=e.Message;
                    trial.status="failed";
                    Debug.LogWarning("WEATHER_SHIPPING_FAILED "+e.Message);
                    break;
                }
                yield return current;
            }
            if (trial.status=="running")
            {
                bool passed=trial.picked && trial.deposited && trial.queuedAfterReload && trial.paidOnce &&
                    trial.paymentSurvivesReload && trial.noSecondPayment;
                trial.status=passed ? "passed" : "failed";
                if(!passed) trial.failure="One or more inventory, queued shipment, payment, or reload checks failed.";
            }
            Flush();
            Debug.Log("WEATHER_SHIPPING_RESULT "+JsonUtility.ToJson(trial));
        }

        ShipmentState Shipment(int index)
        {
            var f=game.State;
            return new ShipmentState {day=f.day,coins=f.coins,bagRadishes=f.Item("radish").produce,
                boxedRadishes=f.shipping.Count("radish"),boxValue=f.shipping.Value,lastSettledDay=f.shipping.lastSettledDay,
                cropOnPlot=f.plots[index].crop,growthNights=f.plots[index].nights};
        }

        void EnterAt(Vector3 target,ScreenPanel panel)
        {
            game.Hud.Close();
            game.Warp(target+Vector3.back*.6f);
            if(!game.Interact() || game.Hud.Panel!=panel)
                throw new InvalidOperationException("Could not enter "+panel+" during shipping regression.");
        }

        void RestAtHome()
        {
            EnterAt(game.World.Door,ScreenPanel.Home);
            int today=game.State.day;
            game.Rest();
            if(game.State.day!=today+1) throw new InvalidOperationException("Shipping-route rest did not advance the day.");
        }

        IEnumerator ShippingRoute(ShipmentTrial t)
        {
            game.Hud.Close();
            t.plot=0;
            var crop=game.State.Definition("radish");
            if(crop==null || game.State.plots[0].crop!=crop.id)
                throw new InvalidOperationException("The originally planted radish is missing on plot 0.");
            t.cropUnitPrice=crop.sell;
            while(!game.State.Ripe(game.State.plots[0]) && t.extraGrowingNights<crop.nights+1)
            {
                if(!game.State.plots[0].wet) yield return Work(0,GardenTool.Water);
                RestAtHome();
                t.extraGrowingNights++;
                yield return null;
            }
            if(!game.State.Ripe(game.State.plots[0])) throw new InvalidOperationException("The watered radish did not ripen.");
            t.beforePick=Shipment(0);
            yield return Work(0,GardenTool.Pick);
            t.afterPick=Shipment(0);
            t.picked=t.afterPick.bagRadishes==t.beforePick.bagRadishes+1 &&
                string.IsNullOrEmpty(t.afterPick.cropOnPlot) && t.afterPick.coins==t.beforePick.coins;
            if(!t.picked) throw new InvalidOperationException("Harvest failed to turn this crop into one bagged radish.");
            EnterAt(game.World.Shipping,ScreenPanel.Shipping);
            game.Ship(crop);
            t.afterDeposit=Shipment(0);
            t.deposited=t.afterDeposit.bagRadishes==t.afterPick.bagRadishes-1 &&
                t.afterDeposit.boxedRadishes==t.afterPick.boxedRadishes+1 &&
                t.afterDeposit.boxValue==t.afterPick.boxValue+t.cropUnitPrice && t.afterDeposit.coins==t.afterPick.coins;
            if(!t.deposited) throw new InvalidOperationException("The box did not receive one radish at its sale price.");
            game.Hud.Close();
            game.Reload();
            yield return null;
            t.afterQueueReload=Shipment(0);
            t.queuedAfterReload=JsonUtility.ToJson(t.afterQueueReload)==JsonUtility.ToJson(t.afterDeposit);
            RestAtHome();
            yield return null;
            t.afterFirstRest=Shipment(0);
            t.paidOnce=t.beforePick.boxValue==0 && t.afterFirstRest.coins==t.beforePick.coins+t.cropUnitPrice &&
                t.afterFirstRest.boxValue==0 && t.afterFirstRest.boxedRadishes==0 &&
                t.afterFirstRest.bagRadishes==t.beforePick.bagRadishes;
            game.Reload();
            yield return null;
            t.afterPaidReload=Shipment(0);
            t.paymentSurvivesReload=JsonUtility.ToJson(t.afterPaidReload)==JsonUtility.ToJson(t.afterFirstRest);
            RestAtHome();
            yield return null;
            t.afterSecondRest=Shipment(0);
            game.Reload();
            yield return null;
            t.afterSecondReload=Shipment(0);
            t.noSecondPayment=t.paidOnce && t.afterSecondRest.coins==t.afterFirstRest.coins &&
                t.afterSecondRest.boxValue==0 && t.afterSecondRest.bagRadishes==t.beforePick.bagRadishes &&
                JsonUtility.ToJson(t.afterSecondReload)==JsonUtility.ToJson(t.afterSecondRest);
        }

        IEnumerator Work(int index, GardenTool tool)
        {
            game.Warp(HarborWorld.Center(index) + Vector3.back*.84f);
            game.SelectTool(tool);
            if (!game.BeginWork(index)) throw new InvalidOperationException($"Cannot begin {tool} on plot {index}.");
            double deadline = Time.realtimeSinceStartupAsDouble+9;
            while (game.Working)
            {
                if (Time.realtimeSinceStartupAsDouble>deadline) throw new TimeoutException("Tool action stalled.");
                yield return null;
            }
        }

        void FrameFarm()
        {
            game.Warp(FarmView);
            game.Player.rotation=Quaternion.Euler(0,155,0);
            game.World.Frame(game.Player.position,true);
        }

        Readback Farm()
        {
            var f = game.State;
            var a=f.plots[0]; var b=f.plots[1]; var old=f.plots[OldCrop];
            return new Readback {
                day=f.day, coins=f.coins, seeds=f.Item("radish").seeds, produce=f.Item("radish").produce,
                aNights=a.nights, bNights=b.nights, aWet=a.wet,bWet=b.wet, aCrop=a.crop,bCrop=b.crop,
                aTilled=a.tilled,bTilled=b.tilled,legacyCrop=old.crop,legacyNights=old.nights,
                legacyTilled=old.tilled,legacyWet=old.wet,
                allPlots=string.Join("|",f.plots.Select(p=>$"{p.tilled},{p.wet},{p.crop},{p.nights}")),
                stock=string.Join("|",f.stock.Select(s=>$"{s.id},{s.seeds},{s.produce}"))
            };
        }

        static readonly Regex Future = new(@"明日|明天|明早|翌日|次日|次晨|预报|預報|tomorrow|forecast", RegexOptions.IgnoreCase);
        static readonly Regex Today = new(@"今日|今天|当日|當日|当前|當前|today|current",RegexOptions.IgnoreCase);
        static readonly Regex WeatherWords = new(@"天气|天氣|晴|雨|阴|陰|云|雲|雾|霧|雪|阳光|陽光|風|微风|大风|海风|河风|春风|sunny|clear|rain|cloud|overcast|fog|mist|wind|snow",RegexOptions.IgnoreCase);
        static readonly Regex Markup = new("<[^>]+>");
        static string Kind(string value)
        {
            if (Regex.IsMatch(value,@"无雨|無雨|没有雨|沒有雨|no rain|rain[- ]free",RegexOptions.IgnoreCase))
                value=Regex.Replace(value,@"无雨|無雨|没有雨|沒有雨|no rain|rain[- ]free","",RegexOptions.IgnoreCase);
            if (Regex.IsMatch(value,@"雨|阵水|rain|shower|drizzle|storm",RegexOptions.IgnoreCase)) return "rain";
            if (Regex.IsMatch(value,@"雪|snow",RegexOptions.IgnoreCase)) return "snow";
            if (Regex.IsMatch(value,@"雾|霧|fog|mist",RegexOptions.IgnoreCase)) return "fog";
            if (Regex.IsMatch(value,@"多云|多雲|阴|陰|薄云|薄雲|cloud|overcast",RegexOptions.IgnoreCase)) return "cloud";
            if (Regex.IsMatch(value,@"晴|阳光|陽光|sunny|clear",RegexOptions.IgnoreCase)) return "sun";
            if (Regex.IsMatch(value,@"微风|微風|大风|大風|海风|海風|河风|河風|春风|春風|wind|breez",RegexOptions.IgnoreCase)) return "wind";
            return "unknown";
        }

        UIRead ReadUI(bool home)
        {
            Canvas.ForceUpdateCanvases();
            var root = GameObject.Find("Harbor HUD").transform;
            var scope = root.Find(home ? "Dialog backdrop" : "Field HUD");
            if (!scope) scope=root;
            var texts=scope.GetComponentsInChildren<Text>(false)
                .Where(t=>t.isActiveAndEnabled && !string.IsNullOrWhiteSpace(t.text))
                .Select(t=>t.text).ToArray();
            var result=new UIRead {
                labels=texts,
                icons=scope.GetComponentsInChildren<Image>(false)
                    .Where(im=>im.isActiveAndEnabled && im.preserveAspect)
                    .Select(im=>im.name).Distinct().ToArray(),
                wording="",kind="unknown"
            };
            var clauses=texts.SelectMany(t=>Markup.Replace(t,"").Split(new[]{'\n','\r','。','；'},StringSplitOptions.RemoveEmptyEntries)).ToArray();
            var choices=new List<(int score,string raw,string kind)>();
            for (int i=0;i<clauses.Length;i++)
            {
                string clause=clauses[i];
                var future=Future.Match(clause);
                if (home && future.Success)
                {
                    string tail=clause.Substring(future.Index);
                    string kind=Kind(tail);
                    if (kind=="unknown" && i+1<clauses.Length && Kind(clauses[i+1])!="unknown" &&
                        !Regex.IsMatch(tail,"订单|訂單|早市"))
                    {
                        tail+=" "+clauses[i+1]; kind=Kind(clauses[i+1]);
                    }
                    if (kind!="unknown") choices.Add((4,clause,kind));
                    continue;
                }
                if (!home && future.Success) clause=clause.Substring(0,future.Index);
                string inferred=Kind(clause);
                if (inferred!="unknown" && WeatherWords.IsMatch(clause))
                    choices.Add((Today.IsMatch(clause) || clause.Contains("天气") || clause.Contains("天氣") ? 3 : 2,clause,inferred));
            }
            // A home explanation can mention rain generically. Only an explicit forecast, or
            // a stand-alone weather label in the home sheet, counts as tomorrow's forecast.
            if (home) choices.RemoveAll(c=>c.score<4 && (Today.IsMatch(c.raw) || c.raw.Trim().Length>6));
            if (choices.Count>0)
            {
                var selected=choices.OrderByDescending(c=>c.score).First();
                result.wording=selected.raw;
                result.kind=selected.kind;
                // Some layouts put the temporal header and weather value in separate Text nodes.
                if (home && Future.IsMatch(selected.raw) && Kind(selected.raw)=="unknown")
                {
                    int pos=Array.IndexOf(clauses,selected.raw);
                    if (pos>=0 && pos+1<clauses.Length) result.wording=selected.raw+"\n"+clauses[pos+1];
                }
            }
            return result;
        }

        static string Hierarchy(Transform at)
        {
            var names=new List<string>();
            while (at) { names.Add(at.name); at=at.parent; }
            names.Reverse();
            return string.Join("/",names);
        }
        static string ColorText(Color color) => ColorUtility.ToHtmlStringRGBA(color);
        static string Vec(Vector3 v) => FormattableString.Invariant($"{v.x:F4},{v.y:F4},{v.z:F4}");
        WorldRead World()
        {
            var camera=game.World.View;
            var sun=RenderSettings.sun;
            var planes=GeometryUtility.CalculateFrustumPlanes(camera);
            var systems = FindObjectsByType<ParticleSystem>(FindObjectsSortMode.None)
                .Select(p => $"{Hierarchy(p.transform)}:playing={p.isPlaying},alive={p.particleCount}").OrderBy(s=>s).ToArray();
            var visual=new List<string>();
            foreach (var r in FindObjectsByType<Renderer>(FindObjectsSortMode.None))
            {
                if (!r.enabled || r.forceRenderingOff || !GeometryUtility.TestPlanesAABB(planes,r.bounds)) continue;
                string path=Hierarchy(r.transform);
                string material=r.sharedMaterial ? r.sharedMaterial.name : "";
                if (Regex.IsMatch(path+" "+material,@"weather|(?<![a-z])rain|drizzle|shower|cloud|mist|fog|sunbeam|wet sheen|雨|雾|霧|晴|天气|天氣",RegexOptions.IgnoreCase))
                    visual.Add(path+" ["+material+"]");
            }
            return new WorldRead {
                sky=ColorText(camera.backgroundColor),ambient=ColorText(RenderSettings.ambientLight),
                directLight=sun?ColorText(sun.color):"",lightIntensity=sun?sun.intensity:0,
                shadowStrength=sun?sun.shadowStrength:0,fog=RenderSettings.fog,fogColor=ColorText(RenderSettings.fogColor),
                camera=Vec(camera.transform.position),forward=Vec(camera.transform.forward),ortho=camera.orthographicSize,
                particleSystems=systems,weatherRenderers=visual.Distinct().OrderBy(s=>s).Take(64).ToArray()
            };
        }

        void Capture(string file,string kind)
        {
            var image=ScreenCapture.CaptureScreenshotAsTexture();
            if (!image) throw new IOException("Screen readback failed.");
            try
            {
                File.WriteAllBytes(Path.Combine(output,file),image.EncodeToJPG(82));
                report.shots.Add(new Shot { day=game.State.day,file=file,look=HarborSceneLooks.Current.id,
                    hudWeather=kind,width=image.width,height=image.height,world=World() });
            }
            finally { Destroy(image); }
        }

        IEnumerator Measure(int day,string kind,string look)
        {
            var timing=new FrameTiming[1];
            var wall=new List<double>();
            var cpu=new List<double>();
            ulong last=0;
            for(int i=0;i<16;i++) { FrameTimingManager.CaptureFrameTimings(); yield return null; }
            long previous=Clock.GetTimestamp();
            var rows=new StringBuilder();
            for(int i=0;i<48;i++)
            {
                FrameTimingManager.CaptureFrameTimings();
                yield return null;
                long now=Clock.GetTimestamp();
                double elapsed=(now-previous)*1000.0/Clock.Frequency;
                previous=now;
                wall.Add(elapsed);
                string unityMs="", timestamp="";
                if (FrameTimingManager.GetLatestTimings(1,timing)>0 && timing[0].frameStartTimestamp!=last &&
                    timing[0].cpuFrameTime>0 && !double.IsNaN(timing[0].cpuFrameTime))
                {
                    last=timing[0].frameStartTimestamp;
                    cpu.Add(timing[0].cpuFrameTime);
                    unityMs=timing[0].cpuFrameTime.ToString("F4",Inv);
                    timestamp=last.ToString(Inv);
                }
                Csv(rows,day,kind,look,i+1,Time.frameCount,elapsed.ToString("F4",Inv),unityMs,timestamp);
            }
            wall.Sort(); cpu.Sort();
            frameCsv.Append(rows);
            report.timings.Add(new Timing {
                day=day,kind=kind,look=look,realIntervals=wall.Count,uniqueUnityCpuSamples=cpu.Count,
                wallP50Ms=Quantile(wall,.5),wallP95Ms=Quantile(wall,.95),
                cpuP50Ms=cpu.Count>0 ? Quantile(cpu,.5).ToString("F4",Inv) : "",
                cpuP95Ms=cpu.Count>0 ? Quantile(cpu,.95).ToString("F4",Inv) : ""
            });
        }
        static double Quantile(List<double> sorted,double fraction) => sorted[Math.Max(0,(int)Math.Ceiling(fraction*sorted.Count)-1)];
        static void Csv(StringBuilder builder,params object[] values)
        {
            builder.AppendLine(string.Join(",",values.Select(v=>"\""+Convert.ToString(v,Inv).Replace("\"","\"\"")+"\"")));
        }
        void Flush()
        {
            File.WriteAllText(Path.Combine(output,"observations.json"),JsonUtility.ToJson(report,true),Utf8);
            File.WriteAllText(Path.Combine(output,"days.csv"),dailyCsv.ToString(),Utf8);
            File.WriteAllText(Path.Combine(output,"frames.csv"),frameCsv.ToString(),Utf8);
        }
    }
}
