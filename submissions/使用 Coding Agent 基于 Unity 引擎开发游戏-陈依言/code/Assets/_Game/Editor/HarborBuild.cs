using System;
using System.IO;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace SproutHarbor.Editor
{
    public static class HarborBuild
    {
        const string Root="Assets/_Game", ScenePath=Root+"/Scenes/Riverside.unity";
        static void Material(string id,string shaderName)
        {
            string path=Root+"/Resources/HarborArt/"+id+".mat";
            var shader=Shader.Find(shaderName);if(!shader)throw new InvalidOperationException("Missing shader "+shaderName);
            var result=AssetDatabase.LoadAssetAtPath<Material>(path);
            if(!result){result=new Material(shader){name=id};AssetDatabase.CreateAsset(result,path);}
            else if(result.shader!=shader){result.shader=shader;EditorUtility.SetDirty(result);}
        }
        static void CheckModel(string id)
        {
            var model=Resources.Load<GameObject>("HarborArt/"+id);
            if(!model) throw new InvalidOperationException("Missing imported FBX "+id);
            var filters=model.GetComponentsInChildren<MeshFilter>();
            if(filters.Length==0) throw new InvalidOperationException("Empty model "+id);
            foreach(var filter in filters)
                if(!filter.sharedMesh.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.Color))
                    throw new InvalidOperationException("Missing painted colour "+id);
        }
        static void CheckStages(string id, CropStage[] stages, int firstNight, int harvestNight)
        {
            if (stages == null) return;
            int previous = firstNight - 1;
            foreach (var stage in stages)
            {
                if (stage == null || stage.afterWetNights <= previous || stage.afterWetNights >= harvestNight ||
                    string.IsNullOrWhiteSpace(stage.label) || string.IsNullOrWhiteSpace(stage.model))
                    throw new InvalidOperationException("Invalid growth stage for "+id);
                CheckModel(stage.model);
                previous = stage.afterWetNights;
            }
        }

        [MenuItem("芽湾/准备河岸场景")]
        public static void Prepare()
        {
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            Material("Painted","SproutHarbor/Painted");Material("Water","SproutHarbor/River");Material("Contact","SproutHarbor/Contact");
            Material("KitchenSteam","SproutHarbor/KitchenSteam");
            Material("FishingMark","SproutHarbor/FishingMark");
            Material("AquariumGlass","SproutHarbor/AquariumGlass");
            CheckModel("RiverAquarium");
            foreach (var outfit in FarmerOutfitCatalog.Current.Outfits)
            {
                if (!Resources.Load<Texture2D>("Interface/" + outfit.icon))
                    throw new InvalidOperationException("Missing outfit icon " + outfit.icon);
                if (!string.IsNullOrEmpty(outfit.model)) CheckModel(outfit.model);
                if (!string.IsNullOrEmpty(outfit.head)) CheckModel(outfit.head);
            }
            foreach (var id in new[] { "FishingRod", "FishingFloat", "FishingRest" }) CheckModel(id);
            foreach(var id in new[]{"Farmer","Aru","AruRainHat","FieldSprinkler","ShippingChest","MarketOrderSign","MarketReceivingTable","OutdoorKitchen","SoupBowl","OrchardCrown","ShoreGrove","Meadow","BankRelief","RiverLanding","Cottage","HarborLantern","Stall","Awning","SeedPacketTray","Hoe","Can","LongSpoutCan","Flowers","FlowerBox","Tree","Shrub","Fence"})
                CheckModel(id);
            var crops=JsonUtility.FromJson<CropCatalog>(Resources.Load<TextAsset>("CropCatalog").text).crops;
            var ids=new System.Collections.Generic.HashSet<string>(StringComparer.Ordinal);
            foreach(var crop in crops)
            {
                if(string.IsNullOrWhiteSpace(crop.id) || !ids.Add(crop.id))
                    throw new InvalidOperationException("Missing or duplicate crop id: "+crop.id);
                if(!float.IsFinite(crop.rootGripHeight) || crop.rootGripHeight<0 ||
                    (crop.rootGripHeight>0 && (!crop.HasSeeds || crop.RepeatHarvest)))
                    throw new InvalidOperationException("Root-pull crops must be single-harvest field crops: "+crop.id);
                if(!string.IsNullOrEmpty(crop.produceModel)) CheckModel(crop.produceModel);
                if(!crop.HasSeeds) continue;
                if(crop.nights<1 || crop.buy<1 || crop.sell<1 || crop.regrowNights<0)
                    throw new InvalidOperationException("Invalid field crop: "+crop.id);
                CheckModel(crop.ripe);
                CheckStages(crop.id,crop.stages,1,crop.nights);
                if (crop.RepeatHarvest)
                {
                    if (crop.regrowStages == null || crop.regrowStages.Length == 0 || crop.regrowStages[0]?.afterWetNights != 0)
                        throw new InvalidOperationException("Missing post-harvest stage for "+crop.id);
                    CheckStages(crop.id,crop.regrowStages,0,crop.regrowNights);
                }
                if (!string.IsNullOrEmpty(crop.plantMaterial) && !Resources.Load<Material>("HarborArt/"+crop.plantMaterial))
                    throw new InvalidOperationException("Missing plant material "+crop.plantMaterial);
            }
            CheckModel("RanchCoop");
            CheckModel("CottageSnow");
            CheckModel("CabinInterior");
            CheckModel("CabinChair");
            CheckModel("CabinTeaTable");
            foreach (var model in new[] { "InsectApricot", "InsectRiverBlue", "InsectMossLantern", "InsectNet" })
                CheckModel(model);
            CheckModel("RanchHen");
            foreach (var pasture in PastureCatalog.Current.Pens)
            {
                CheckModel(pasture.animal);
                CheckModel(pasture.plotModel);
                CheckModel(pasture.barnModel);
            }
            var sampleFarm=FarmState.Create(crops);
            foreach(var product in sampleFarm.products)
                if(product is not Crop)CheckModel(product.produceModel);
            foreach(var recipe in sampleFarm.recipes)
            {
                if(!string.IsNullOrEmpty(recipe.servingModel) && !Resources.Load<GameObject>("HarborArt/"+recipe.servingModel))
                    throw new InvalidOperationException("Missing serving model for "+recipe.id+": "+recipe.servingModel);
            }
            if(!File.Exists(ScenePath)){
                var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);new GameObject("Sprout Harbor",typeof(HarborGame));EditorSceneManager.SaveScene(scene,ScenePath);
            }
            EditorBuildSettings.RemoveConfigObject("com.unity.input.settings.actions");
            EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(ScenePath,true)};
            PlayerSettings.enableFrameTimingStats=true;
            PlayerSettings.companyName="SproutHarbor";PlayerSettings.productName="Sprout Harbor";PlayerSettings.SetApplicationIdentifier(UnityEditor.Build.NamedBuildTarget.Standalone,"com.sproutharbor.farm");
            AssetDatabase.SaveAssets();
        }
        [MenuItem("芽湾/构建 Windows 试玩版")]
        public static void Windows()
        {
            Prepare();
            HarborShelterLight.WriteSpecBake();
            ShippingStudyRunner.Run();
            Directory.CreateDirectory("Builds/Windows");
            var report=BuildPipeline.BuildPlayer(new BuildPlayerOptions{scenes=new[]{ScenePath},locationPathName="Builds/Windows/SproutHarbor.exe",target=BuildTarget.StandaloneWindows64,options=BuildOptions.None});
            Debug.Log($"SPROUT_BUILD {report.summary.result} errors={report.summary.totalErrors} bytes={report.summary.totalSize}");
            if(report.summary.result!=BuildResult.Succeeded || report.summary.totalErrors>0)throw new InvalidOperationException("Windows build failed");
        }
    }
}
