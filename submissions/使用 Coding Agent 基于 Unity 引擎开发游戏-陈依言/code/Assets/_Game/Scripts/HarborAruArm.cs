using System;
using UnityEngine;

namespace SproutHarbor
{
    internal sealed class HarborAruArm
    {
        readonly Transform merchant, shoulder, elbow, paw;
        readonly Quaternion shoulderRest, elbowRest;

        internal HarborAruArm(Transform merchant)
        {
            this.merchant=merchant;
            var bones=merchant.GetComponentsInChildren<Transform>();
            shoulder=Array.Find(bones,joint=>joint.name=="AruShoulder");
            elbow=Array.Find(bones,joint=>joint.name=="AruElbow");
            paw=Array.Find(bones,joint=>joint.name=="AruPaw");
            if(!shoulder || !elbow || !paw || elbow.parent!=shoulder || paw.parent!=elbow)
                throw new InvalidOperationException("Aru's receiving arm needs a shoulder, elbow and paw in one chain.");
            shoulderRest=shoulder.localRotation;
            elbowRest=elbow.localRotation;
        }

        internal void Reset()
        {
            shoulder.localRotation=shoulderRest;
            elbow.localRotation=elbowRest;
        }

        internal Vector3 ElbowPosition => elbow.position;

        internal (float neutralGap, float posedGap) Reach(Vector3 target, Vector3 elbowHint, float weight)
        {
            Reset();
            Vector3 origin=shoulder.position;
            Vector3 idle=paw.position;
            float neutralGap=Vector3.Distance(idle,target);
            if(weight<=0f)return (neutralGap,neutralGap);

            Vector3 requested=Vector3.Lerp(idle,target,weight)-origin;
            if(requested.sqrMagnitude<.000001f)return (neutralGap,neutralGap);
            float upper=Vector3.Distance(origin,elbow.position);
            float lower=Vector3.Distance(elbow.position,idle);
            float distance=Mathf.Clamp(requested.magnitude,Mathf.Abs(upper-lower)+.001f,upper+lower-.001f);
            Vector3 direction=requested.normalized;

            // The elbow lies on a circle around the target ray. Its hint selects
            // the shoulder-to-paw plane, so the arm can clear the counter.
            Vector3 natural=Vector3.ProjectOnPlane(elbow.position-origin,direction);
            Vector3 outside=Vector3.ProjectOnPlane(elbowHint,direction);
            Vector3 bend=Vector3.Slerp(natural.normalized,outside.normalized,weight).normalized;
            if(bend.sqrMagnitude<.001f)bend=Vector3.Cross(direction,merchant.forward).normalized;

            float along=(upper*upper+distance*distance-lower*lower)/(2f*distance);
            float rise=Mathf.Sqrt(Mathf.Max(0f,upper*upper-along*along));
            Vector3 elbowGoal=origin+direction*along+bend*rise;
            Vector3 pawGoal=origin+direction*distance;
            shoulder.rotation=Quaternion.FromToRotation(elbow.position-origin,elbowGoal-origin)*shoulder.rotation;
            elbow.rotation=Quaternion.FromToRotation(paw.position-elbow.position,pawGoal-elbow.position)*elbow.rotation;
            return (neutralGap,Vector3.Distance(paw.position,target));
        }
    }
}
