using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    internal sealed class HarborContacts
    {
        readonly List<Vector3> vertices=new();
        readonly List<Vector2> uvs=new();
        readonly List<int> triangles=new();
        public void Add(Vector3 p,float width,float depth)
        {
            int n=vertices.Count;
            foreach(var q in new[]{new Vector2(-1,-1),new Vector2(-1,1),new Vector2(1,1),new Vector2(1,-1)}){
                vertices.Add(p+new Vector3(q.x*width,0,q.y*depth));uvs.Add(q*.5f+Vector2.one*.5f);
            }
            triangles.AddRange(new[]{n,n+1,n+2,n,n+2,n+3});
        }
        public Transform Build(Transform parent)
        {
            var mesh=new Mesh{name="Contact shadows"};mesh.SetVertices(vertices);mesh.SetUVs(0,uvs);mesh.SetTriangles(triangles,0);mesh.RecalculateBounds();
            var go=new GameObject("Contact shadows",typeof(MeshFilter),typeof(MeshRenderer));go.transform.SetParent(parent,false);
            go.GetComponent<MeshFilter>().sharedMesh=mesh;var r=go.GetComponent<MeshRenderer>();r.sharedMaterial=Resources.Load<Material>("HarborArt/Contact");r.shadowCastingMode=ShadowCastingMode.Off;r.receiveShadows=false;
            return go.transform;
        }
    }
}
