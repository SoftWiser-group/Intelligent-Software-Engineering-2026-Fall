using System;
using UnityEngine;

namespace SproutHarbor
{
    internal sealed class HarborTrailWater
    {
        // Keep the constant array sizes in sync with Water/TrailPuddles.hlsl.
        const int BasinCapacity=6, ContactCapacity=4;
        internal const float ContactLifetime=.64f;
        internal static readonly int Wetness=Shader.PropertyToID("_HarborTrailWetness");
        internal static readonly int BasinCount=Shader.PropertyToID("_HarborTrailBasinCount");
        static readonly int Centers=Shader.PropertyToID("_HarborTrailCenters");
        static readonly int Axes=Shader.PropertyToID("_HarborTrailAxes");
        static readonly int Contacts=Shader.PropertyToID("_HarborTrailContacts");

        [Serializable]
        sealed class BasinFile
        {
            public Basin[] basins;
        }

        [Serializable]
        sealed class Basin
        {
            public string id;
            public float x,z,eastRadius,northRadius,angle;
        }

        readonly Basin[] basins;
        readonly Vector4[] axes=new Vector4[BasinCapacity];
        readonly Vector4[] contacts=new Vector4[ContactCapacity];
        int nextContact;
        internal bool Raining {get;private set;}
        internal int StepCount {get;private set;}
        internal int Count => basins.Length;
        internal Vector3 LastContact {get;private set;}
        internal float LastContactTime {get;private set;}

        internal HarborTrailWater()
        {
            var source=Resources.Load<TextAsset>("TrailBasins");
            var layout=source ? JsonUtility.FromJson<BasinFile>(source.text) : null;
            basins=layout?.basins ?? throw new InvalidOperationException("Missing TrailBasins layout");
            if (basins.Length>BasinCapacity) throw new InvalidOperationException("Too many trail basins");
            var centers=new Vector4[BasinCapacity];
            for(int i=0;i<basins.Length;i++)
            {
                var b=basins[i];
                if (b.eastRadius<=0 || b.northRadius<=0) throw new InvalidOperationException("Trail basin needs positive radii: "+b.id);
                float angle=b.angle*Mathf.Deg2Rad;
                float u=Mathf.Cos(angle),v=Mathf.Sin(angle);
                centers[i]=new Vector4(b.x,b.z,Mathf.Min(b.eastRadius,b.northRadius),i*1.37f);
                axes[i]=new Vector4(u/b.eastRadius,v/b.eastRadius,-v/b.northRadius,u/b.northRadius);
            }
            Shader.SetGlobalVectorArray(Centers,centers);
            Shader.SetGlobalVectorArray(Axes,axes);
            Shader.SetGlobalFloat(BasinCount,basins.Length);
            Shader.SetGlobalFloat(Wetness,0);
            ClearContacts();
        }

        internal Vector3 Center(string id)
        {
            var b=Array.Find(basins,entry=>entry.id==id);
            return b==null ? throw new ArgumentException("Unknown trail basin",nameof(id)) : new Vector3(b.x,0,b.z);
        }

        internal void SetWeather(bool raining)
        {
            if(Raining==raining)return;
            Raining=raining;
            Shader.SetGlobalFloat(Wetness,raining ? 1f : 0f);
            ClearContacts();
        }

        internal bool LandStep(Vector3 sole,float seconds)
        {
            if(!Raining || !OverWater(sole))return false;
            // Four short-lived impulses are enough for a sprint. Only boot arrivals upload them.
            contacts[nextContact]=new Vector4(sole.x,sole.z,seconds,1f);
            nextContact=(nextContact+1)%contacts.Length;
            LastContact=sole;
            LastContactTime=seconds;
            StepCount++;
            Shader.SetGlobalVectorArray(Contacts,contacts);
            return true;
        }

        bool OverWater(Vector3 sole)
        {
            for(int i=0;i<basins.Length;i++)
            {
                var b=basins[i];
                var frame=axes[i];
                float x=sole.x-b.x,z=sole.z-b.z;
                float u=x*frame.x+z*frame.y,v=x*frame.z+z*frame.w;
                // The inner ellipse stays inside the painted edge, even where it curves inward.
                if(u*u+v*v<=.65f)return true;
            }
            return false;
        }

        internal void ClearContacts()
        {
            Array.Clear(contacts,0,contacts.Length);
            nextContact=0;
            LastContactTime=float.NegativeInfinity;
            Shader.SetGlobalVectorArray(Contacts,contacts);
        }
    }
}
