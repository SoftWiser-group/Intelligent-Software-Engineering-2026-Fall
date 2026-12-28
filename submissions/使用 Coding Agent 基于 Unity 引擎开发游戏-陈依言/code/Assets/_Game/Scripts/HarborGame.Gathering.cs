using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const float GatherSeconds = 1.06f;
        const float FruitRelease = .36f;
        OrchardTree pickingTree;
        Quaternion treeRest;
        internal HarborGatherBasket GatherBasket { get; private set; }

        bool BeginGather(OrchardTree tree)
        {
            if (State.Remaining(tree.id) == 0 || State.Item(tree.cropId).produce >= FarmState.StackLimit)
                return false;
            var trunk = World.FruitTreeTransform(tree.id);
            var direction = Flat(trunk.position-Player.position);
            if (direction.sqrMagnitude > .001f) Player.rotation = Quaternion.LookRotation(direction);
            GatherBasket ??= new HarborGatherBasket(World);
            GatherBasket.Open(State.Definition(tree.cropId).produceModel);
            pickingTree=tree;treeRest=trunk.localRotation;
            actionTime=0;applied=false;locked=-1;
            var palms=rig.HoldGatherBasket(0,0);
            GatherBasket.Hold(palms.left,palms.right);
            return true;
        }

        void TickGather(float dt)
        {
            actionTime+=dt;
            float progress=Mathf.Clamp01(actionTime/GatherSeconds);
            var trunk=World.FruitTreeTransform(pickingTree.id);
            float shake=Mathf.InverseLerp(.20f,.86f,progress);
            float sway=Mathf.Sin(shake*Mathf.PI*4f)*(1f-shake)*2.7f;
            trunk.localRotation=treeRest*Quaternion.AngleAxis(sway,Vector3.forward);
            var palms=rig.HoldGatherBasket(progress,GatherBasket.Impact(progress));
            GatherBasket.Hold(palms.left,palms.right);
            if (!applied && progress >= FruitRelease)
            {
                applied=true;
                if (State.Harvest(pickingTree.id,out int taken,out string message))
                {
                    int remaining=State.Remaining(pickingTree.id);
                    GatherBasket.Release(pickingTree.id,remaining,taken,progress);
                    World.Sound.Play(HarborCue.Harvest);
                    World.Orchard.SetFruitCount(pickingTree.id,remaining);
                    Save();
                    Hud.Refresh();
                }
                Hud.Toast(message);
            }
            GatherBasket.Tick(progress);
            if (progress >= 1f) EndGather();
        }

        void EndGather()
        {
            if (pickingTree == null) return;
            World.FruitTreeTransform(pickingTree.id).localRotation=treeRest;
            pickingTree=null;actionTime=-1;
            GatherBasket.Close();
            rig.ReleaseGatherPose();
        }
    }
}
