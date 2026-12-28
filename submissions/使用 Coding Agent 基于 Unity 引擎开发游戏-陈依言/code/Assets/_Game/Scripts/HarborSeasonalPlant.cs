using System;
using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    internal sealed class HarborSeasonalPlant
    {
        readonly Dictionary<string, MeshRenderer> phases = new();
        internal MeshRenderer Visible { get; private set; }

        internal HarborSeasonalPlant(Transform model)
        {
            foreach (var part in model.GetComponentsInChildren<MeshRenderer>(true))
            {
                if (!phases.TryAdd(part.name, part))
                    throw new InvalidOperationException($"Duplicate flower phase {part.name} in {model.name}");
                part.enabled = false;
            }
        }

        internal void Apply(string phase)
        {
            if (Visible && Visible.name == phase) return;
            if (!phases.TryGetValue(phase, out var next))
                throw new InvalidOperationException($"Missing seasonal mesh {phase}");
            if (Visible) Visible.enabled = false;
            Visible = next;
            Visible.enabled = true;
        }
    }
}
