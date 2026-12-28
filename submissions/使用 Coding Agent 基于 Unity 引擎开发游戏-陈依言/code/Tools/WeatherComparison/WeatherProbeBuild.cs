using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace SproutHarbor.Editor
{
    public static class WeatherProbeBuild
    {
        public static void Windows()
        {
            string exe = Environment.GetEnvironmentVariable("HARBOR_WEATHER_BUILD");
            if (string.IsNullOrWhiteSpace(exe) || !Path.IsPathRooted(exe) ||
                !string.Equals(Path.GetExtension(exe), ".exe", StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException("HARBOR_WEATHER_BUILD must be an absolute .exe path.");
            string normal = Path.GetFullPath(Path.Combine(Application.dataPath, "../Builds/Windows")) + Path.DirectorySeparatorChar;
            if (Path.GetFullPath(exe).StartsWith(normal, StringComparison.OrdinalIgnoreCase))
                throw new ArgumentException("Use a separate evaluation build directory.");
            HarborBuild.Prepare();
            Directory.CreateDirectory(Path.GetDirectoryName(exe));
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions {
                scenes = new[] { "Assets/_Game/Scenes/Riverside.unity" },
                locationPathName = exe, target = BuildTarget.StandaloneWindows64, options = BuildOptions.None
            });
            Debug.Log($"WEATHER_PROBE_BUILD {report.summary.result} errors={report.summary.totalErrors} {exe}");
            if (report.summary.result != BuildResult.Succeeded || report.summary.totalErrors != 0)
                throw new InvalidOperationException("Weather evaluation build failed.");
        }
    }
}
