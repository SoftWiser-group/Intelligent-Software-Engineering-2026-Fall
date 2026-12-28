using UnityEngine;

namespace SproutHarbor
{
    internal sealed partial class FarmerRig
    {
        sealed class GaitLeg
        {
            readonly Joint hip;
            readonly Transform knee, boot;
            readonly Quaternion kneeRest, bootLocalRest, bootRest;
            readonly Vector3 upperAxis, lowerAxis, localSole;
            readonly float upperLength, lowerLength;

            public readonly float Side;
            public Vector3 Goal, LiftFrom;
            Vector3 lastSolved, solveGoal;
            bool steeringLanding;
            public bool Planted;

            public GaitLeg(Joint hip, Transform knee, Transform boot, Transform root, Transform visual, float side)
            {
                this.hip=hip;this.knee=knee;this.boot=boot;Side=side;
                knee.SetParent(hip.node,true);
                boot.SetParent(knee,true);
                kneeRest=knee.localRotation;
                bootLocalRest=boot.localRotation;
                bootRest=Quaternion.Inverse(root.rotation)*boot.rotation;
                upperAxis=hip.node.InverseTransformDirection((knee.position-hip.node.position).normalized);
                lowerAxis=knee.InverseTransformDirection((boot.position-knee.position).normalized);
                upperLength=Vector3.Distance(knee.position,hip.node.position);
                lowerLength=Vector3.Distance(boot.position,knee.position);
                localSole=boot.InverseTransformPoint(visual.TransformPoint(new Vector3(side*.109f,SoleHeight,.036f)));
            }

            public Vector3 Sole => boot.TransformPoint(localSole);

            public void ResetKneeAndBoot()
            {
                knee.localRotation=kneeRest;
                boot.localRotation=bootLocalRest;
            }

            Vector3 AnkleTarget(Transform root,Vector3 sole) =>
                sole-(root.rotation*bootRest)*Vector3.Scale(localSole,boot.lossyScale);

            public void ResetLanding(Vector3 sole)
            {
                Goal=LiftFrom=lastSolved=sole;
                steeringLanding=false;
            }

            public float RequiredPelvisDrop(Transform root,float dt,bool turning)
            {
                // A direction change can move a predicted landing by half a stride.
                // Carry the actual previous shoe point into the solve to limit each jump.
                solveGoal=(turning || steeringLanding) && dt>0 ? Vector3.MoveTowards(lastSolved,Goal,7.5f*dt) : Goal;
                steeringLanding=(solveGoal-Goal).sqrMagnitude>.000001f;
                Vector3 ankle=AnkleTarget(root,solveGoal);
                Vector3 delta=hip.node.position-ankle;
                float reachable=upperLength+lowerLength-.004f;
                float height=Mathf.Sqrt(Mathf.Max(.0064f,reachable*reachable-delta.x*delta.x-delta.z*delta.z));
                return Mathf.Max(0,delta.y-height);
            }

            public void Solve(Transform root)
            {
                hip.Angle(0);
                knee.localRotation=kneeRest;
                Vector3 hipPosition=hip.node.position;
                Vector3 target=AnkleTarget(root,solveGoal)-hipPosition;
                float distance=Mathf.Clamp(target.magnitude,Mathf.Abs(upperLength-lowerLength)+.001f,upperLength+lowerLength-.001f);
                Vector3 axis=target.sqrMagnitude>.000001f ? target.normalized : Vector3.down;
                Vector3 pole=Vector3.ProjectOnPlane(root.forward,axis).normalized;
                float along=(upperLength*upperLength+distance*distance-lowerLength*lowerLength)/(2f*distance);
                float bend=Mathf.Sqrt(Mathf.Max(0,upperLength*upperLength-along*along));
                Vector3 kneeTarget=hipPosition+axis*along+pole*bend;
                hip.node.rotation=Quaternion.FromToRotation(hip.node.TransformDirection(upperAxis),kneeTarget-hipPosition)*hip.node.rotation;
                knee.rotation=Quaternion.FromToRotation(knee.TransformDirection(lowerAxis),hipPosition+axis*distance-knee.position)*knee.rotation;
                boot.rotation=root.rotation*bootRest;
                lastSolved=Sole;
            }
        }

        GaitLeg gaitLeft,gaitRight;
        Vector3 motorTravel;
        float stepPhase, runMix, settleTime=.24f, pelvisDrop, turnRecovery;
        bool moving, goalsReady;
        internal bool StudyLegacyGait { get; set; }
        internal Vector3 StudySole(bool left) => (left?gaitLeft:gaitRight).Sole;
        internal bool StudyStance(bool left) => (left?gaitLeft:gaitRight).Planted;

        internal void SetMotorTravel(Vector3 delta) => motorTravel=delta;
        internal void ResetGait()
        {
            goalsReady=false;
            moving=false;
            settleTime=.24f;
            stepPhase=0;
            phase=0;
            pelvisDrop=0;
            turnRecovery=0;
            motorTravel=Vector3.zero;
        }

        Vector3 NeutralSole(GaitLeg leg)
        {
            Vector3 point=root.TransformPoint(new Vector3(leg.Side*.109f,0,.036f)*visual.localScale.x);
            return OnFloor(point);
        }

        Vector3 OnFloor(Vector3 point)
        {
            // Bottom of the imported boot is at .030m; the sampling point is at .072m.
            int cell=world.GridAt(point);
            bool tile=cell>=0 && Vector3.Distance(new Vector3(point.x,0,point.z),HarborWorld.Center(cell))<.70f;
            point.y=(tile?.067f:.003f)+(SoleHeight-.030f)*visual.localScale.y;
            return point;
        }

        void StepLeg(GaitLeg leg,float progress,float support,float stride,float lift,Vector3 heading,bool restart)
        {
            bool planted=progress<support;
            if(restart || planted!=leg.Planted)
            {
                leg.Planted=planted;
                leg.LiftFrom=leg.Goal;
                if(planted)
                {
                    leg.Goal=OnFloor(leg.Goal);
                    if (!restart)
                    {
                        if (world.Cottage.Active) world.Sound.Play(HarborCue.Wood);
                        else
                        {
                            bool wet = world.TrailWater.LandStep(leg.Goal, Time.time);
                            bool field = world.OnWorkedSoil(leg.Goal);
                            var cue = wet ? HarborCue.Puddle : field ? HarborCue.Soil
                                : world.WinterSurface.WinterClimate ? HarborCue.Snow : HarborCue.Grass;
                            world.Sound.Play(cue);
                            if (!field && world.WinterSurface.Covered)
                                world.WinterSurface.LandStep(leg.Goal, heading, (int)leg.Side);
                        }
                    }
                }
            }
            if(planted)return;

            float swing=Mathf.Clamp01((progress-support)/(1-support));
            float advance=(1-progress+support*.5f)*stride;
            var landing=OnFloor(NeutralSole(leg)+heading*advance);
            leg.Goal=Vector3.Lerp(leg.LiftFrom,landing,Mathf.SmoothStep(0,1,swing));
            leg.Goal.y+=lift*Mathf.Sin(swing*Mathf.PI);
        }

        void SettleLeg(GaitLeg leg,float elapsed)
        {
            float t=Mathf.Clamp01(elapsed/.17f);
            var rest=NeutralSole(leg);
            leg.Goal=Vector3.Lerp(leg.LiftFrom,rest,Mathf.SmoothStep(0,1,t));
            float lift=Mathf.Min(.040f,Vector3.Distance(leg.LiftFrom,rest)*.24f);
            leg.Goal.y+=lift*Mathf.Sin(t*Mathf.PI);
            leg.Planted=t>=1 || t<=0;
        }

        float AdvanceGait(float dt,bool allowTravel)
        {
            Vector3 travel=allowTravel?motorTravel:Vector3.zero;
            motorTravel=Vector3.zero;
            float speed=dt>.0001f ? travel.magnitude/dt : 0;
            bool stepping=speed>.085f;
            float armSwing=0;
            turnRecovery=Mathf.Max(0,turnRecovery-dt);
            if(!goalsReady)
            {
                goalsReady=true;
                gaitLeft.ResetLanding(NeutralSole(gaitLeft));
                gaitRight.ResetLanding(NeutralSole(gaitRight));
            }
            if(stepping)
            {
                var heading=travel.normalized;
                // Keep the landing transition through the following step. The hips can
                // finish turning before both short legs have reached their new supports.
                if(Vector3.Dot(root.forward,heading)<.93f)turnRecovery=.28f;
                bool restart=!moving;
                runMix=Mathf.MoveTowards(runMix,Mathf.InverseLerp(3.05f,4.90f,speed),dt*6f);
                float support=Mathf.Lerp(.57f,.46f,runMix);
                float stride=Mathf.Lerp(.84f,1.11f,runMix);
                if(restart)stepPhase=Mathf.Max(0,support-.5f);
                stepPhase=Mathf.Repeat(stepPhase+travel.magnitude/stride,1f);
                float lift=Mathf.Lerp(.104f,.149f,runMix);
                StepLeg(gaitLeft,stepPhase,support,stride,lift,heading,restart);
                StepLeg(gaitRight,Mathf.Repeat(stepPhase+.5f,1f),support,stride,lift,heading,restart);
                armSwing=Mathf.Sin(stepPhase*2*Mathf.PI)*Mathf.Lerp(17f,30f,runMix)*Mathf.Clamp01(speed/2.1f);
            }
            else
            {
                if(moving)
                {
                    settleTime=0;
                    gaitLeft.LiftFrom=gaitLeft.Goal;
                    gaitRight.LiftFrom=gaitRight.Goal;
                }
                settleTime=Mathf.Min(.24f,settleTime+dt);
                SettleLeg(gaitLeft,settleTime);
                SettleLeg(gaitRight,settleTime-.055f);
            }
            moving=stepping;

            leftLeg.Angle(0);rightLeg.Angle(0);
            gaitLeft.ResetKneeAndBoot();gaitRight.ResetKneeAndBoot();
            visual.localPosition=Vector3.zero;
            bool turning=turnRecovery>0;
            float supportDrop=Mathf.Min(.205f,Mathf.Max(gaitLeft.RequiredPelvisDrop(root,dt,turning),gaitRight.RequiredPelvisDrop(root,dt,turning)));
            float breathing=.005f*(1+Mathf.Sin(phase*2));
            float strideBob=stepping?.012f*Mathf.Abs(Mathf.Sin(stepPhase*2*Mathf.PI)):0;
            float wanted=supportDrop+breathing+strideBob;
            pelvisDrop=Mathf.Max(wanted,Mathf.MoveTowards(pelvisDrop,wanted,dt*.72f));
            visual.localPosition=Vector3.down*pelvisDrop;
            gaitLeft.Solve(root);
            gaitRight.Solve(root);
            return armSwing;
        }

        void LegacyLegs(float phase,float stride,bool moving)
        {
            // Match the old rigid-leg swing on the new model for the locomotion study.
            motorTravel=Vector3.zero;
            leftLeg.Angle(-stride);rightLeg.Angle(stride);
            gaitLeft.ResetKneeAndBoot();gaitRight.ResetKneeAndBoot();
            gaitLeft.Planted=moving && Mathf.Cos(phase)<0;
            gaitRight.Planted=moving && !gaitLeft.Planted;
        }
    }
}
