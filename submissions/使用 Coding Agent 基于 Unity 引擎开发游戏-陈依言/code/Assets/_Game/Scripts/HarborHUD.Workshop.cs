using UnityEngine;

namespace SproutHarbor
{
    internal sealed partial class HarborHUD
    {
        void WorkshopSheet()
        {
            const float width = 462;
            const float cardWidth = width - 40;
            var sheet = BeginSheet(ScreenPanel.Workshop, "木工台", "workbench", width);
            var list = List(sheet, width, out var viewport);
            float y = 0;
            foreach (var plan in WorkshopCatalog.Current.Plans)
            {
                var output = plan.Output;
                float height = Mathf.Max(71, 40 + 23 * Mathf.CeilToInt(plan.needs.Length / 2f));
                var row = Top(list, output.id, 0, y, cardWidth, height);
                Surface(row, Biscuit);
                Icon(row, output.icon, 11, 8, 51);
                TextAt(row, output.label, 73, 4, cardWidth - 190, 29, 20, Ink, true);
                for (int i = 0; i < plan.needs.Length; i++)
                {
                    var need = plan.needs[i];
                    var material = WorkshopCatalog.Current.Material(need.id);
                    int stocked = game.State.Item(need.id).produce;
                    float left = 73 + i % 2 * 112;
                    float top = 36 + i / 2 * 23;
                    Icon(row, material.id, left, top, 22);
                    TextAt(row, $"{stocked}/{need.count}", left + 27, top, 78, 22,
                        16, stocked < need.count ? Clay : Subtle);
                }

                bool full = game.State.CountGarden(output.id) >= output.limit;
                Button(row, "制作" + output.label, full ? "已满" : "制作", cardWidth - 102, 16, 92, 39,
                    () => game.CraftFurniture(plan), game.State.WorkshopCapacity(plan) > 0, true);
                y += height + 8;
            }
            FinishSheet(sheet, viewport, list, width, Mathf.Max(0, y - 8));
        }
    }
}
