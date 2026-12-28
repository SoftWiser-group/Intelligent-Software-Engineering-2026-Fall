using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    internal enum CharacterLineMode { Off, Vibe, Spec }

    internal sealed class HarborCharacterLines
    {
        internal readonly struct Surface
        {
            public Surface(Renderer renderer)
            {
                Renderer = renderer;
                skinned = renderer as SkinnedMeshRenderer;
                rigid = skinned ? null : renderer.GetComponent<MeshFilter>();
            }

            readonly SkinnedMeshRenderer skinned;
            readonly MeshFilter rigid;
            public Renderer Renderer { get; }
            public Mesh Mesh => skinned ? skinned.sharedMesh : rigid ? rigid.sharedMesh : null;
        }

        static readonly Dictionary<Camera, HarborCharacterLines> cameras = new();
        readonly List<Surface> surfaces = new(16);
        readonly Camera view;

        public HarborCharacterLines(Camera view)
        {
            this.view = view;
            cameras.Add(view, this);
        }

        public CharacterLineMode Mode { get; private set; }
        internal IReadOnlyList<Surface> Surfaces => surfaces;
        public void Select(CharacterLineMode mode) => Mode = mode;

        public void Register(Transform root)
        {
            foreach (var surface in root.GetComponentsInChildren<Renderer>(true))
                if (surface is MeshRenderer or SkinnedMeshRenderer) surfaces.Add(new Surface(surface));
        }

        internal static HarborCharacterLines For(Camera view) => cameras.GetValueOrDefault(view);

        internal void Release() => cameras.Remove(view);
    }
}
