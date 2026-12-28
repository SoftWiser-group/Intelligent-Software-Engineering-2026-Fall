using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const float PullDuration=.92f, LiftStart=.36f, ClearSoil=.66f, PackRoot=.81f;
        internal Transform RootPullPlant { get; private set; }
        internal float RootPullProgress => pullCrop==null ? -1f : Mathf.Clamp01(actionTime/PullDuration);
        Crop pullCrop;
        Plot pullPlot;
        Vector3 plantedPosition, plantedScale;
        Quaternion plantedRotation;
        bool rootTransferred, approachingRoot;
        Vector3 rootStand;
        float approachTime, stalledTime;
        readonly RaycastHit[] rootObstacles=new RaycastHit[8];

        void StartRootPull(int cell)
        {
            var plot=State.plots[cell];
            var crop=State.Definition(plot.crop);
            if(crop==null || crop.rootGripHeight<=0 || crop.RepeatHarvest || State.HarvestBlockReason(plot,crop)!=null)return;
            var plant=World.PlantAt(cell);
            if(!plant)return;
            pullPlot=plot;
            pullCrop=crop;
            RootPullPlant=plant;
            plantedPosition=plant.position;
            plantedRotation=plant.rotation;
            plantedScale=plant.localScale;
            rootTransferred=false;
            float distance=Vector3.Distance(Flat(Player.position),Flat(plantedPosition));
            approachingRoot=distance>.92f || distance<.37f;
            var outward=Flat(Player.position-plantedPosition);
            if(outward.sqrMagnitude<.001f)outward=-Player.forward;
            rootStand=Flat(plantedPosition)+outward.normalized*(distance<.37f?.58f:.76f);
            approachTime=stalledTime=0;
            if(RootPathBlocked()){StopBlockedPull();return;}
            Hud.ClearToast();
            if(!approachingRoot)FaceRoot();
        }

        void FaceRoot()
        {
            var direction=Flat(plantedPosition-Player.position);
            if(direction.sqrMagnitude>.001f)
                Player.rotation=Quaternion.LookRotation(direction);
        }

        bool RootPathBlocked()
        {
            // Check the corridor between the free hand and the crown, including the final reach.
            var from=Player.position+Vector3.up*.38f;
            var to=plantedPosition+Vector3.up*.23f;
            var ray=to-from;
            int count=Physics.SphereCastNonAlloc(from,.085f,ray.normalized,rootObstacles,
                ray.magnitude,Physics.DefaultRaycastLayers,QueryTriggerInteraction.Ignore);
            for(int i=0;i<count;i++)
                if(rootObstacles[i].collider!=controller)return true;
            return false;
        }

        void StopBlockedPull()
        {
            EndRootPull();
            Hud.Toast("换一侧靠近菜畦");
        }

        void ApproachRoot(float dt)
        {
            var step=rootStand-Flat(Player.position);
            float distance=step.magnitude;
            if(distance<=.025f)
            {
                if(RootPathBlocked()){StopBlockedPull();return;}
                approachingRoot=false;
                FaceRoot();
                return;
            }
            // Reuse normal walking speed, world bounds and CharacterController collisions.
            float magnitude=Mathf.Min(1f,distance/(3.05f*Mathf.Max(.001f,dt)));
            MoveFarmer(step.normalized*magnitude,false,dt);
            rig.Tick(GardenTool.Pick,walkSpeed,-1f,dt);
            float remaining=(rootStand-Flat(Player.position)).magnitude;
            approachTime+=dt;
            stalledTime=distance-remaining<.25f*dt ? stalledTime+dt : 0f;
            if(stalledTime>.17f || approachTime>1.1f)StopBlockedPull();
        }

        void YieldHarvestToMovement(Vector3 move)
        {
            if(move.sqrMagnitude<.03f || !Working || pickingTree!=null || actionTool!=GardenTool.Pick)return;
            if(pullCrop!=null)
            {
                var toward=Flat(plantedPosition-Player.position).normalized;
                bool backingAway=actionTime<PullDuration*LiftStart && Vector3.Dot(move,toward)<-.20f;
                if(rootTransferred || backingAway)EndRootPull();
            }
            else if(applied)
            {
                locked=-1;
                actionTime=-1;
            }
        }

        void TickRootPull(float dt)
        {
            if(!RootPullPlant || !rootTransferred && (World.PlantAt(locked)!=RootPullPlant
                || State.plots[locked]!=pullPlot || pullPlot.crop!=pullCrop.id))
            {
                EndRootPull();
                return;
            }
            if(approachingRoot){ApproachRoot(dt);return;}
            float previous=RootPullProgress;
            actionTime+=dt;
            float phase=RootPullProgress;
            if(previous<LiftStart && phase>=LiftStart)
            {
                var blocked=State.HarvestBlockReason(pullPlot,pullCrop);
                if(blocked!=null){Hud.Toast(blocked);EndRootPull();return;}
                if(RootPathBlocked()){StopBlockedPull();return;}
                Burst(locked,GardenTool.Hoe,rootSoil:true);
            }
            float gripHeight=pullCrop.rootGripHeight*plantedScale.y;
            Vector3 groundGrip=plantedPosition+plantedRotation*Vector3.up*gripHeight;
            float lift=Mathf.SmoothStep(0f,1f,Mathf.InverseLerp(LiftStart,ClearSoil,phase));
            Vector3 hand=rig.PullRoot(phase,lift,groundGrip);
            float rock=Mathf.Sin(Mathf.InverseLerp(.23f,LiftStart,phase)*Mathf.PI)*3f;
            var tilt=Quaternion.AngleAxis(rock-13f*lift,Player.forward)*plantedRotation;
            float size=1f-Mathf.SmoothStep(0f,.92f,Mathf.InverseLerp(PackRoot,1f,phase));
            RootPullPlant.localScale=plantedScale*size;
            var grip=phase<LiftStart ? groundGrip : hand;
            RootPullPlant.SetPositionAndRotation(grip-tilt*Vector3.up*(gripHeight*size),tilt);
            if(!applied && phase>=PackRoot)
            {
                applied=true;
                ApplyWork();
                if(!rootTransferred){EndRootPull();return;}
            }
            if(phase>=1f)EndRootPull();
        }

        void EndRootPull()
        {
            if(pullCrop==null)return;
            if(RootPullPlant)
            {
                if(rootTransferred)
                {
                    RootPullPlant.gameObject.SetActive(false);
                    Destroy(RootPullPlant.gameObject);
                }
                else
                {
                    RootPullPlant.SetPositionAndRotation(plantedPosition,plantedRotation);
                    RootPullPlant.localScale=plantedScale;
                }
            }
            RootPullPlant=null;
            pullCrop=null;
            pullPlot=null;
            rootTransferred=false;
            approachingRoot=false;
            locked=-1;
            actionTime=-1;
            rig.EndRootPose();
            rig.Tick(Tool,0,-1,0);
        }
    }
}
