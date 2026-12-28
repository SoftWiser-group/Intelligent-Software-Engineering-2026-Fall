using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborHUD
    {
        ScreenPanel receiptSource = ScreenPanel.Shipping;

        void ReceiptLink(RectTransform parent, ScreenPanel source, float x, float y, float width)
        {
            var link = Top(parent,"查看出货单",x,y,width,42);
            Surface(link,Biscuit);
            Icon(link,"shipping_receipt",9,4,34,"crate");
            TextAt(link,"上次出货单",51,0,width-62,42,18,Ink,true);
            Bind(link,() =>
            {
                receiptSource = source;
                Open(ScreenPanel.ShippingReceipt);
            });
        }

        void ShippingSheet()
        {
            const float width = 592;
            const float inner = width - 40;
            var farm = game.State;
            var sheet = BeginSheet(ScreenPanel.Shipping,"河岸出货箱","crate",width);
            TextAt(sheet,"明早到账",26,80,108,36,19,Subtle);
            Icon(sheet,"coin",130,85,26);
            var value = TextAt(sheet,$"{farm.shipping.Value} 枚",162,80,177,36,21,Clay,true);
            value.name = "预计到账";
            if (farm.shipping.LastReceipt != null)
                ReceiptLink(sheet,ScreenPanel.Shipping,width-196,77,176);

            var items = List(sheet,width,out var viewport,129);
            float top = 0;
            foreach (string id in farm.ShippingGoods())
            {
                int stock = farm.ShippingStock(id);
                int stored = farm.shipping.Count(id);
                if (stock <= 0 && stored <= 0) continue;

                string name = farm.ShippingName(id);
                var entry = Top(items,name,0,top,inner,66);
                Surface(entry,Biscuit);
                Icon(entry,id,7,10,44,"crate");
                TextAt(entry,name,62,4,131,29,20,Ink,true);
                if (stock > 0)
                {
                    var quote = TextAt(entry,$"{farm.ShippingPrice(id)} 枚/件",190,4,77,29,15,Subtle,false,TextAnchor.MiddleRight);
                    FitReceiptNumber(quote,15);
                }
                TextAt(entry,$"篮中 {stock}　箱内 {stored}",62,32,215,27,16,Subtle);
                Button(entry,"放入"+name,"放一件",277,12,121,42,()=>game.Ship(id),farm.CanShip(id),true);
                Button(entry,"撤回"+name,"取一件",407,12,135,42,()=>game.Unship(id),farm.CanWithdraw(id));
                top += 72;
            }
            if (top == 0)
            {
                var empty = Top(items,"空箱",0,0,inner,62);
                Surface(empty,Biscuit);
                TextAt(empty,"收成和料理都可以寄售",12,0,inner-24,62,18,Subtle,false,TextAnchor.MiddleCenter);
                top = 68;
            }
            FinishSheet(sheet,viewport,items,width,top-6);
            if (toastPanel.gameObject.activeSelf) toastPanel.SetAsLastSibling();
        }

        void ShippingReceiptSheet()
        {
            const float width = 526;
            const float inner = width - 40;
            var farm = game.State;
            var receipt = farm.shipping.LastReceipt;
            if (receipt == null) { Open(receiptSource); return; }

            var sheet = BeginSheet(ScreenPanel.ShippingReceipt,"出货到账单","shipping_receipt",width);
            var total = Top(sheet,"到账摘要",20,82,inner,54);
            Surface(total,Hex("f5e5ca"));
            TextAt(total,FarmCalendar.On(receipt.day).Label,16,0,150,54,21,Ink,true).name = "结算日";
            TextAt(total,"实收",inner-231,0,52,54,17,Subtle,false,TextAnchor.MiddleRight);
            Icon(total,"coin",inner-167,15,24);
            var paid = TextAt(total,$"{receipt.total} 枚",inner-140,0,124,54,23,Clay,true,TextAnchor.MiddleRight);
            paid.name = "实收合计";
            FitReceiptNumber(paid,23);

            var items = List(sheet,width,out var viewport,151);
            float top = 0;
            foreach (var line in receipt.lines)
            {
                var entry = Top(items,$"出货明细-{line.itemId}-{line.unitPrice}",0,top,inner,52);
                Icon(entry,line.itemId,7,5,40,"crate");
                TextAt(entry,farm.ShippingName(line.itemId),57,0,154,50,19,Ink,true).name = "货名";
                var unit = TextAt(entry,$"{line.quantity} × {line.unitPrice} 枚",211,0,143,50,16,Subtle,false,TextAnchor.MiddleRight);
                unit.name = "数量单价";
                FitReceiptNumber(unit,16);
                var amount = TextAt(entry,$"{line.Amount} 枚",360,0,inner-370,50,19,Ink,true,TextAnchor.MiddleRight);
                amount.name = "小计";
                FitReceiptNumber(amount,19);
                var rule = Top(entry,"",8,51,inner-16,1);
                rule.gameObject.AddComponent<Image>().color = Quiet;
                top += 52;
            }
            string back = receiptSource == ScreenPanel.Home ? "返回农舍" : "返回出货箱";
            FinishSheet(sheet,viewport,items,width,top,back,receiptSource);
        }

        static void FitReceiptNumber(Text label, int size)
        {
            label.resizeTextForBestFit = true;
            label.resizeTextMinSize = 12;
            label.resizeTextMaxSize = size;
        }
    }
}
