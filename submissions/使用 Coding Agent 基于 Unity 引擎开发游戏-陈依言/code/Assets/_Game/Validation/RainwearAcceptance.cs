using System;
using System.Collections;
using System.Linq;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        static void RestoreClothes((MeshFilter filter, Mesh mesh, Material paint)[] clothes)
        {
            foreach (var part in clothes)
            {
                part.filter.sharedMesh = part.mesh;
                part.filter.GetComponent<MeshRenderer>().sharedMaterial = part.paint;
            }
        }

        IEnumerator CheckRainwear()
        {
            Need(game.IsMarketSlice && game.State.day==28 && game.State.RainTomorrow && !game.State.IsRainy,
                "start on the last dry spring day");
            var head=Array.Find(game.Player.GetComponentsInChildren<MeshFilter>(), filter=>filter.name=="FarmerHead");
            Need(head && head.sharedMesh && head.sharedMesh.name=="FarmerHead","the forecast replaced the straw hat early");
            var straw=head.sharedMesh;
            var renderer=head.GetComponent<MeshRenderer>();
            var material=renderer.sharedMaterial;
            var pivot=head.transform.localPosition;
            int rendererCount=game.Player.GetComponentsInChildren<MeshRenderer>().Length;
            var motor=game.Player.GetComponent<CharacterController>();
            float radius=motor.radius;
            float height=motor.height;
            var workwear = game.Player.GetComponentsInChildren<MeshFilter>(true)
                .Where(filter => filter != head && filter.name.StartsWith("Farmer", StringComparison.Ordinal))
                .Select(filter => (filter, mesh: filter.sharedMesh, paint: filter.GetComponent<MeshRenderer>().sharedMaterial))
                .ToArray();

            yield return SleepAndCheckMorning();
            var oilskin=head.sharedMesh;
            Need(game.State.day==29 && oilskin && oilskin.name=="FarmerRainHead" && oilskin!=straw
                && oilskin.subMeshCount==1 && head.GetComponent<MeshRenderer>()==renderer
                && game.Player.GetComponentsInChildren<MeshRenderer>().Length==rendererCount,
                "the wet morning did not replace the hat on the existing renderer");
            var oilskinParts = workwear.Where(part => part.filter.sharedMesh != part.mesh)
                .Select(part => (part.filter, mesh: part.filter.sharedMesh, paint: part.filter.GetComponent<MeshRenderer>().sharedMaterial))
                .ToArray();
            Need(oilskinParts.Length == 7 && oilskinParts.All(part =>
                    part.mesh.subMeshCount == 1 && part.mesh.HasVertexAttribute(UnityEngine.Rendering.VertexAttribute.TexCoord1)),
                "The jacket, sleeves and boots did not receive their material tags");
            Need(renderer.sharedMaterial==material && head.transform.localPosition==pivot &&
                motor.radius==radius && motor.height==height,"weather changed the head pivot, paint or player bounds");
            // Measure the authored FBX bounds in rig axes. The import keeps the
            // mesh's original axes, which need not be the player's local axes.
            (float bottom,float top) Extent(Mesh mesh,Vector3 direction)
            {
                var axis=head.transform.InverseTransformDirection(direction);
                float centre=Vector3.Dot(mesh.bounds.center,axis);
                float half=Vector3.Dot(mesh.bounds.extents,new Vector3(Mathf.Abs(axis.x),Mathf.Abs(axis.y),Mathf.Abs(axis.z)));
                return (centre-half,centre+half);
            }

            var oldHeight=Extent(straw,Vector3.up);
            var newHeight=Extent(oilskin,Vector3.up);
            var oldWidth=Extent(straw,game.Player.right);
            var newWidth=Extent(oilskin,game.Player.right);
            Need(Mathf.Abs(newHeight.bottom-oldHeight.bottom)<.003f &&
                newWidth.top-newWidth.bottom<oldWidth.top-oldWidth.bottom && newHeight.top>oldHeight.top,
                $"off-axis rain head or loss of silhouette, vertical {oldHeight} to {newHeight}, across {oldWidth} to {newWidth}");

            game.State.day=30;
            game.World.Refresh(game.State);
            Need(head.sharedMesh==straw && workwear.All(part => part.filter.sharedMesh == part.mesh),
                "the clear preview did not put the work clothes back");
            game.Reload();
            Need(game.State.day==29 && head.sharedMesh==oilskin && oilskinParts.All(part => part.filter.sharedMesh == part.mesh),
                "loading the rainy morning did not re-equip the full outfit");

            if(shots!=null)
            {
                var eye=game.World.View;
                var step=game.World.TrailWater.Center("cottage")+Vector3.back*.20f;
                game.Warp(step);
                game.Player.rotation=Quaternion.Euler(0,146,0);
                var focus=game.Player.position+Vector3.up*.92f;
                var offset=new Vector3(.65f,.96f,-1f).normalized;
                float clock=Shader.GetGlobalFloat("_HarborStudyClock");
                float timeScale=Time.timeScale;
                game.enabled=false;
                Time.timeScale=0;
                Shader.SetGlobalFloat("_HarborStudyClock",2.25f);
                var canvas=GameObject.Find("Harbor HUD").GetComponent<Canvas>();
                canvas.enabled=false;
                eye.transform.SetPositionAndRotation(focus+offset*20f,Quaternion.LookRotation(-offset));
                eye.orthographicSize=1.45f;
                try
                {
                    if (CaptureRequested("Farmer-StrawInRain"))
                    {
                        RestoreClothes(workwear);
                        head.sharedMesh = straw;
                        yield return Picture("Farmer-StrawInRain");
                    }
                    head.sharedMesh = oilskin;
                    RestoreClothes(workwear);
                    yield return Picture("Rainwear-Before");
                    RestoreClothes(oilskinParts);
                    yield return Picture("Rainwear-After");
                    if (CaptureRequested("Farmer-Oilskin")) yield return Picture("Farmer-Oilskin");
                }
                finally
                {
                    head.sharedMesh=oilskin;
                    RestoreClothes(oilskinParts);
                    canvas.enabled=true;
                    game.enabled=true;
                    Time.timeScale=timeScale;
                    Shader.SetGlobalFloat("_HarborStudyClock",clock);
                }
            }

            const int cell=4;
            game.SelectTool(GardenTool.Pick);
            game.World.SetZoom(2.25f);
            var root=HarborWorld.Center(cell);
            var approach=new Vector3(-.67f,0,-.31f);
            game.Warp(root+approach);
            game.Player.rotation=Quaternion.LookRotation(-approach);
            var standing=head.transform.rotation;
            int before=game.State.Item("radish").produce;
            Need(game.BeginWork(cell),"the rainy harvest did not start");
            float lean=0f;
            for(int frame=0;frame<90 && game.Working;frame++)
            {
                yield return rendered;
                Need(head.sharedMesh==oilskin && head.transform.localPosition==pivot,"the cap detached during the pull");
                float angle=Quaternion.Angle(standing,head.transform.rotation);
                if(lean<60f && angle>=60f && CaptureRequested("Farmer-PullingInRain"))
                    WritePlayerPicture("Farmer-PullingInRain");
                lean=Mathf.Max(lean,angle);
            }
            Need(!game.Working && lean>60f && game.State.Item("radish").produce==before+1
                && oilskinParts.All(part => part.filter.sharedMesh == part.mesh),
                "the farmer did not keep the rainwear through the full harvest");

            yield return SleepAndCheckMorning();
            game.Reload();
            Need(game.State.day==30 && !game.State.IsRainy && head.sharedMesh==straw && renderer.sharedMaterial==material,
                "the head did not return to the straw hat after rain");
            Need(workwear.All(part => part.filter.sharedMesh == part.mesh &&
                part.filter.GetComponent<MeshRenderer>().sharedMaterial == part.paint), "Workwear did not come back after rain");
            Debug.Log($"SPROUT_RAINWEAR_OUTFIT meshes={oilskinParts.Length} triangles={oilskinParts.Sum(part => (long)part.mesh.GetIndexCount(0)/3)}");
            Debug.Log(FormattableString.Invariant($"SPROUT_RAINWEAR dry=28 wet=29 clear=30 sameRenderer=true strawTris={straw.GetIndexCount(0)/3} oilskinTris={oilskin.GetIndexCount(0)/3} slots={oilskin.subMeshCount} pullBendDeg={lean:F1} picked=1 reload=true screen={Screen.width}x{Screen.height}"));
        }
    }
}
