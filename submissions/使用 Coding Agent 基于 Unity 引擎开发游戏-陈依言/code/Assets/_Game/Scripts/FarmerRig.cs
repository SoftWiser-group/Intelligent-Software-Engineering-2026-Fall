using UnityEngine;

namespace SproutHarbor
{
    internal sealed partial class FarmerRig
    {
        struct Joint
        {
            public Transform node;
            public Quaternion neutral;
            public Vector3 axis;
            public void Angle(float a){if(node)node.localRotation=Quaternion.AngleAxis(a,axis)*neutral;}
        }
        readonly Transform root, visual, grip, hoe, can;
        readonly HarborWorld world;
        readonly HarborGame game;
        // Outlet at the centre of the rose in model_long_spout_can.py, in Unity local space.
        static readonly Vector3 RoseOutlet = new(0,.178f,.540f);
        Transform longCan;
        CanPourView pour;
        Joint head,leftArm,rightArm,leftLeg,rightLeg;
        readonly Vector3 leftSole,rightSole,leftPalm;
        const float SoleHeight=.072f;
        float phase, canLift;
        public FarmerRig(HarborWorld world,Transform player,HarborGame game)
        {
            this.world=world;
            this.game=game;
            root=player;
            visual=world.Model("Farmer",Vector3.zero,1.22f,0,player);
            world.CharacterLines.Register(visual);
            var nodes=visual.GetComponentsInChildren<Transform>();
            Joint Bind(string name,Vector3 axis){
                var t=System.Array.Find(nodes,x=>x.name==name);
                if(!t)throw new System.InvalidOperationException("Missing farmer joint "+name);
                return new Joint{node=t,neutral=t.localRotation,axis=t.parent.InverseTransformDirection(visual.TransformDirection(axis)).normalized};
            }
            head=Bind("FarmerHead",Vector3.up);leftArm=Bind("FarmerArmL",Vector3.right);rightArm=Bind("FarmerArmR",Vector3.right);
            BindAttire();
            leftLeg=Bind("FarmerLegL",Vector3.right);rightLeg=Bind("FarmerLegR",Vector3.right);
            leftSole=leftLeg.node.InverseTransformPoint(visual.TransformPoint(new Vector3(-.109f,SoleHeight,.036f)));
            rightSole=rightLeg.node.InverseTransformPoint(visual.TransformPoint(new Vector3(.109f,SoleHeight,.036f)));
            gaitLeft=new GaitLeg(leftLeg,Bind("FarmerShinL",Vector3.right).node,Bind("FarmerBootL",Vector3.right).node,root,visual,-1);
            gaitRight=new GaitLeg(rightLeg,Bind("FarmerShinR",Vector3.right).node,Bind("FarmerBootR",Vector3.right).node,root,visual,1);
            leftPalm=leftArm.node.InverseTransformPoint(visual.TransformPoint(new Vector3(-.267f,.55f,.03f)));
            grip=new GameObject("Tool grip").transform;grip.SetParent(visual,false);grip.localPosition=new(.267f,.55f,.03f);grip.SetParent(rightArm.node,true);
            hoe=world.Model("Hoe",Vector3.zero,1,0,grip);can=world.Model("Can",Vector3.zero,1,0,grip);
        }
        internal Vector3 HandoffPoint => grip.position + Vector3.up*.035f;

        internal void OfferMarketGoods(Vector3 towards, float lift)
        {
            if(lift<=0f)return;
            var shoulder=rightArm.node.position;
            var raised=Quaternion.FromToRotation(grip.position-shoulder,towards-shoulder)*rightArm.node.rotation;
            rightArm.node.rotation=Quaternion.Slerp(rightArm.node.rotation,raised,lift);
            leftArm.Angle(-18f*lift);
            hoe.gameObject.SetActive(false);
            ShowCan(false);
            ShowRod(false);
        }

        // Pitch around the hips, counter-rotate the boots, then line up the actual palm
        // with the leaf base. As the farmer straightens, the held root follows the palm.
        public Vector3 PullRoot(float progress,float lift,Vector3 groundGrip)
        {
            float reach=Mathf.SmoothStep(0f,1f,Mathf.InverseLerp(0,.28f,progress));
            float recover=Mathf.SmoothStep(0f,1f,Mathf.InverseLerp(.80f,1f,progress));
            float pose=reach*(1f-recover);
            float brace=pose*(1f-lift);
            float pitch=Mathf.Lerp(77f,-4f,lift)*pose;
            // Turn only the torso towards the pulling hand. The motor and planted feet
            // keep the aim direction used to select the next crop.
            var lean=Quaternion.Euler(pitch,-29f*pose,0);
            var hips=Vector3.up*(.445f*visual.localScale.y);
            visual.localPosition=hips-lean*hips;
            visual.localRotation=lean;
            head.Angle(-6f*brace);
            rightArm.Angle(-pitch-Mathf.Lerp(16f,95f,lift)*pose);
            leftArm.Angle(-pitch-Mathf.Lerp(21f,54f,lift)*pose);
            leftLeg.Angle(-pitch+28f*brace);
            rightLeg.Angle(-pitch-21f*brace);
            gaitLeft.ResetKneeAndBoot();gaitRight.ResetKneeAndBoot();
            visual.position+=(groundGrip-grip.position)*brace;
            PlantBoot(leftLeg,leftSole,-.109f);
            PlantBoot(rightLeg,rightSole,.109f);
            hoe.gameObject.SetActive(false);
            ShowCan(false);
            pour?.Show(Vector3.zero,0,-1f);
            return grip.position;
        }

        void PlantBoot(Joint leg,Vector3 soleInLeg,float side)
        {
            var hip=leg.node.position;
            var plantedSole=root.TransformPoint(new Vector3(side,SoleHeight,.036f)*visual.localScale.y);
            var actual=leg.node.TransformPoint(soleInLeg)-hip;
            leg.node.rotation=Quaternion.FromToRotation(actual,plantedSole-hip)*leg.node.rotation;
        }

        public void EndRootPose()
        {
            visual.localRotation=Quaternion.identity;
            ResetGait();
        }

        internal (Vector3 left, Vector3 right) HoldGatherBasket(float progress, float impact)
        {
            float lift = Mathf.SmoothStep(0f,1f,Mathf.InverseLerp(0f,.30f,progress))
                * (1f-Mathf.SmoothStep(0f,1f,Mathf.InverseLerp(.90f,1f,progress)));
            ResetGait();
            visual.localPosition=Vector3.zero;
            head.Angle(0);
            leftLeg.Angle(0);rightLeg.Angle(0);
            gaitLeft.ResetKneeAndBoot();gaitRight.ResetKneeAndBoot();
            leftArm.Angle(0);rightArm.Angle(0);
            var height=.78f+.117f*lift-.036f*impact;
            var center=root.TransformPoint(new Vector3(0,height,.47f));
            AimPalm(leftArm.node,leftArm.node.TransformPoint(leftPalm),center-root.right*.35f);
            AimPalm(rightArm.node,grip.position,center+root.right*.35f);
            canLift=0;
            hoe.gameObject.SetActive(false);
            ShowCan(false);
            pour?.Show(Vector3.zero,0,-1f);
            return (leftArm.node.TransformPoint(leftPalm),grip.position);
        }

        internal Vector3 CookingHand => grip.position;

        internal Vector3 CookGrip(Vector3 scoop, float pose)
        {
            var pitch=Quaternion.AngleAxis(17f*pose,Vector3.right);
            var hip=Vector3.up*(.445f*visual.localScale.y);
            visual.localRotation=pitch;
            visual.localPosition=hip-pitch*hip;
            rightArm.Angle(0);
            leftArm.Angle(-22f*pose);
            leftLeg.Angle(-17f*pose);
            rightLeg.Angle(-17f*pose);
            gaitLeft.ResetKneeAndBoot();
            gaitRight.ResetKneeAndBoot();
            PlantBoot(leftLeg,leftSole,-.109f);
            PlantBoot(rightLeg,rightSole,.109f);

            var shoulder=rightArm.node.position;
            var shoulderToScoop=scoop-shoulder;
            float distance=shoulderToScoop.magnitude;
            var axis=shoulderToScoop/distance;
            float arm=(grip.position-shoulder).magnitude;
            float utensil=HarborCookMotion.LadleLength;
            // The palm lies on both the arm's reach sphere and the ladle's reach sphere.
            float along=Mathf.Clamp((distance*distance+arm*arm-utensil*utensil)/(2f*distance),-arm,arm);
            float high=Mathf.Sqrt(Mathf.Max(0,arm*arm-along*along));
            var up=Vector3.ProjectOnPlane(Vector3.up,axis).normalized;
            var hand=shoulder+axis*along+up*high;
            var rotation=Quaternion.FromToRotation(grip.position-shoulder,hand-shoulder)*rightArm.node.rotation;
            rightArm.node.rotation=Quaternion.Slerp(rightArm.node.rotation,rotation,pose);
            hoe.gameObject.SetActive(false);
            ShowCan(false);
            return grip.position;
        }

        internal void EndCookPose() => visual.localRotation=Quaternion.identity;

        static void AimPalm(Transform shoulder, Vector3 palm, Vector3 target) =>
            shoulder.rotation = Quaternion.FromToRotation(palm-shoulder.position,target-shoulder.position)*shoulder.rotation;

        internal void ReleaseGatherPose()
        {
            leftArm.Angle(0);rightArm.Angle(0);
            ResetGait();
        }
        void ShowCan(bool equipped)
        {
            bool useLongCan=equipped && game.State.HasRowCan;
            if(useLongCan && !longCan)
                longCan=world.Model("LongSpoutCan",Vector3.zero,1,0,grip);
            can.gameObject.SetActive(equipped && !useLongCan);
            if(longCan) longCan.gameObject.SetActive(useLongCan);
        }

        public void Tick(GardenTool tool,float movement,float action,float dt)
        {
            phase+=dt*(StudyLegacyGait && movement>.03f?8.7f:2.6f);
            float stride;
            if(StudyLegacyGait)
            {
                stride=Mathf.Sin(phase)*Mathf.Clamp01(movement)*25;
                visual.localPosition=Vector3.up*(.012f*Mathf.Sin(phase*2)+.023f*Mathf.Abs(stride)/25);
                LegacyLegs(phase,stride,movement>.03f);
            }
            else stride=AdvanceGait(dt,action<0);
            float swing=action>=0?Mathf.Sin(action*Mathf.PI):0;
            float work=action>=0?Mathf.Sin(Mathf.Min(1f,action/.57f)*Mathf.PI*.5f)*Mathf.Sin((1-action)*Mathf.PI*.5f):0;
            float ready=game.ChargingWater ? Mathf.SmoothStep(0,1,game.WaterCharge01) : 0;
            canLift=tool==GardenTool.Water ? Mathf.MoveTowards(canLift,ready,dt*6f) : 0;
            head.Angle(4f*Mathf.Sin(phase*.55f));leftArm.Angle(stride+swing*18-6*canLift);
            rightArm.Angle(-stride-35*swing+59*work-24*canLift);
            grip.localRotation=Quaternion.Inverse(rightArm.node.rotation)*root.rotation*Quaternion.Euler(Mathf.Lerp(-13,44,work)-14*canLift,0,0);
            hoe.gameObject.SetActive(tool==GardenTool.Hoe);ShowCan(tool==GardenTool.Water);
            ShowRod(tool==GardenTool.Fish);
            if(tool==GardenTool.Fish)CarryRod();
            int wetCells=tool==GardenTool.Water && game.State.HasRowCan && action>=0 ? game.PouringCells : 0;
            if(wetCells!=0)
            {
                pour??=new CanPourView(world,game.transform);
                pour.Show(longCan.TransformPoint(RoseOutlet),wetCells,action);
            }
            else pour?.Show(Vector3.zero,0,-1f);
        }
        internal void Dispose()
        {
            world.RainChanged-=ApplyAttire;
            pour?.Dispose();
        }
    }
}
