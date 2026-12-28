using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEngine;
using SproutHarbor.Study;

namespace SproutHarbor.Editor
{
    public static class ShippingStudyRunner
    {
        [Serializable] sealed class Arm { public string name; public int passed; public List<ShippingObservation> cases; }
        [Serializable] sealed class Report { public string engine, serializer, whenUtc; public Arm[] arms; }

        [MenuItem("芽湾/验收出货箱候选")]
        public static void Run()
        {
            var report = new Report {
                engine=Application.unityVersion, serializer="UnityEngine.JsonUtility", whenUtc=DateTime.UtcNow.ToString("o"),
                arms=new[] {
                    Evaluate("spec",typeof(global::SproutHarbor.ShippingBox)),
                    Evaluate("dialogue",typeof(global::SproutHarbor.Study.Dialogue.ShippingBox))
                }
            };
            string logPath = Path.Combine(Application.dataPath, "../Logs/ShippingStudy.json");
            Directory.CreateDirectory(Path.GetDirectoryName(logPath));
            File.WriteAllText(logPath, JsonUtility.ToJson(report,true));
            foreach (var arm in report.arms)
                Debug.Log($"SPROUT_SHIPPING_STUDY {arm.name} passed={arm.passed}/{arm.cases.Count} failures={string.Join(",",arm.cases.Where(x=>!x.passed).Select(x=>x.id))} serializer={report.serializer}");
            if (report.arms[0].cases.Any(x=>!x.passed) || report.arms[1].cases.Any(x=>!x.passed && x.group=="shared"))
                throw new InvalidOperationException("Shipping study regression; see Logs/ShippingStudy.json");
        }

        static Arm Evaluate(string name, Type type)
        {
            var cases = ShippingStudyCases.Run(type, (box,t) => JsonUtility.FromJson(JsonUtility.ToJson(box),t));
            return new Arm {name=name, cases=cases, passed=cases.Count(x=>x.passed)};
        }
    }
}
