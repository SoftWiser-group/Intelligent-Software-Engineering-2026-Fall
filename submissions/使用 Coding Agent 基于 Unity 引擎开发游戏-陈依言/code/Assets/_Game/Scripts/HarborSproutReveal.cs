using UnityEngine;

namespace SproutHarbor
{
    internal sealed class HarborSproutReveal
    {
        const float Reach = 2.16f;
        const float Duration = .84f;

        struct Shoot
        {
            public Transform model;
            public Vector3 size;
            public Quaternion rotation;
            public float elapsed;
        }

        readonly Shoot[] shoots = new Shoot[FarmState.Side*FarmState.Side];
        internal int Pending { get; private set; }
        internal int Playing { get; private set; }
        internal int Finished { get; private set; }

        internal void Queue(int cell,Transform model)
        {
            ref var shoot=ref shoots[cell];
            shoot=new Shoot {model=model,size=model.localScale,rotation=model.localRotation};
            Pending|=1<<cell;
            Pose(ref shoot,cell,0f);
        }

        internal void Tick(Vector3 player,float dt)
        {
            int active=Pending | Playing;
            if(active==0)return;
            var feet=new Vector3(player.x,0,player.z);
            for(int cell=0;cell<shoots.Length;cell++)
            {
                int bit=1<<cell;
                if((active & bit)==0)continue;
                if((Pending & bit)!=0)
                {
                    if((HarborWorld.Center(cell)-feet).sqrMagnitude>Reach*Reach)continue;
                    Pending&=~bit;
                    Playing|=bit;
                }
                ref var shoot=ref shoots[cell];
                shoot.elapsed+=dt;
                if(shoot.elapsed>=Duration)
                {
                    Cancel(cell);
                    Finished|=bit;
                }
                else Pose(ref shoot,cell,shoot.elapsed/Duration);
            }
        }

        static void Pose(ref Shoot shoot,int cell,float t)
        {
            // Unfurl above the same soil anchor. The slight overshoot eases into
            // the authored leaf spread without moving the base of the plant.
            float close=1f-t;
            float spread=1f-close*close*close;
            float flex=Mathf.Sin(t*Mathf.PI)*.052f;
            float across=Mathf.Lerp(.53f,1f,spread)+flex;
            float height=Mathf.Lerp(.72f,1f,spread)+flex*.38f;
            shoot.model.localScale=Vector3.Scale(shoot.size,new Vector3(across,height,across));
            float tilt=(cell%2==0?1f:-1f)*11f*(1f-spread);
            shoot.model.localRotation=shoot.rotation*Quaternion.AngleAxis(tilt,Vector3.forward);
        }

        internal void Cancel(int cell)
        {
            int bit=1<<cell;
            Pending&=~bit;
            Playing&=~bit;
            ref var shoot=ref shoots[cell];
            if(shoot.model)
            {
                shoot.model.localScale=shoot.size;
                shoot.model.localRotation=shoot.rotation;
            }
            shoot=default;
        }

        internal void Clear()
        {
            int active=Pending | Playing;
            for(int cell=0;cell<shoots.Length && active!=0;cell++)
            {
                int bit=1<<cell;
                if((active & bit)==0)continue;
                Cancel(cell);
                active&=~bit;
            }
            Finished=0;
        }
    }
}
