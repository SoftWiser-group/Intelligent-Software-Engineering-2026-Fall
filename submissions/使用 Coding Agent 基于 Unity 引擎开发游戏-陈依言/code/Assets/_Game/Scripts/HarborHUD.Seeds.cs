using System;
using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborHUD
    {
        Sprite PacketIcon(Crop crop) => IconSprite(crop.id+"_seed","seed");

        void SeedOffer(RectTransform list,RectTransform sheet,Crop crop,float width,float top)
        {
            int limit=game.State.MaxSeedPurchase(crop);
            float singleWidth=limit>=2 ? width-85 : width;
            var row=Top(list,"购买"+crop.name+"种",0,top,singleWidth,42);
            Surface(row,limit>0 ? Biscuit : Quiet);
            Bind(row,()=>game.Buy(crop),limit>0);
            Icon(row,crop.id+"_seed",6,1,40,"seed");
            TextAt(row,crop.name+"种",51,0,singleWidth-175,22,18,Ink,true);
            TextAt(row,$"买1袋 · {crop.buy}枚",singleWidth-118,0,107,22,17,limit>0?Ink:Subtle,true,TextAnchor.MiddleRight);
            string growing=crop.RepeatHarvest ? $"湿土{crop.nights}晚初收 · 每{crop.regrowNights}晚再收" : $"湿土{crop.nights}晚成熟";
            var comparison=TextAt(row,$"{growing}　·　卖{crop.sell}枚/个",51,21,singleWidth-61,20,15,Subtle);
            comparison.name="收成行情-"+crop.id;
            if(limit>=2)
                Button(list,"选择袋数-"+crop.id,"选袋数",width-79,top,79,42,
                    ()=>ChooseSeedQuantity(sheet,crop),fill:Paper);
        }

        RectTransform BeginQuantitySheet(RectTransform owner,string title,float width)
        {
            sheetBehindQuantity=owner;
            owner.gameObject.SetActive(false);
            quantityCard=Card((RectTransform)overlay.transform,title,owner.anchorMin,owner.anchoredPosition,new(width,240),Paper);
            return quantityCard;
        }

        void QuantityStepper(RectTransform items,string label,string unit,string countId,string maxId,
            int capacity,int quickCount,Action<int> changed)
        {
            bool quick=quickCount>1 && quickCount<capacity;
            TextAt(items,label,0,0,86,42,18,Ink,true);
            var amount=TextAt(items,"",134,0,62,42,20,Ink,true,TextAnchor.MiddleCenter);
            amount.name=countId;
            int selected=2;
            Button less=null,more=null,shortcut=null,maximum=null;
            void SetEnabled(Button button,bool enabled)
            {
                if(!button)return;
                button.interactable=enabled;
                button.targetGraphic.color=enabled ? Biscuit : Quiet;
                button.GetComponentInChildren<Text>().color=enabled ? Ink : Subtle;
            }
            void Select(int value)
            {
                selected=Mathf.Clamp(value,1,capacity);
                amount.text=$"{selected} {unit}";
                SetEnabled(less,selected>1);
                SetEnabled(more,selected<capacity);
                SetEnabled(maximum,selected<capacity);
                SetEnabled(shortcut,selected!=quickCount);
                changed(selected);
            }
            less=Button(items,"减少"+unit+"数","−",88,0,44,42,()=>Select(selected-1));
            more=Button(items,"增加"+unit+"数","+",198,0,44,42,()=>Select(selected+1));
            if(quick)
                shortcut=Button(items,"选择四袋",quickCount+"袋",248,0,52,42,()=>Select(quickCount));
            float maxX=quick ? 305 : 271;
            maximum=Button(items,maxId,"最多",maxX,0,364-maxX,42,()=>Select(capacity));
            Select(2);
        }

        void ChooseSeedQuantity(RectTransform shop,Crop crop)
        {
            int limit=game.State.MaxSeedPurchase(crop);
            if(limit<2){Open(ScreenPanel.Market);return;}
            const float width=404,inner=364;
            var card=BeginQuantitySheet(shop,"种子袋数",width);
            Icon(card,crop.id+"_seed",18,10,68,"seed");
            TextAt(card,crop.name+"种",96,13,width-117,32,25,Ink,true);
            TextAt(card,$"每袋 {crop.buy} 枚   ·   篮中 {game.State.Item(crop.id).seeds} 袋",
                97,47,width-117,27,17,Subtle);
            var items=List(card,width,out var viewport,87);
            var bill=Top(items,"种子货单",0,57,inner,85);
            Surface(bill,Biscuit).raycastTarget=false;
            TextAt(bill,"合计",16,5,110,38,19,Ink,true);
            var total=TextAt(bill,"",128,5,inner-145,38,24,Clay,true,TextAnchor.MiddleRight);
            total.name="种子订单合计";
            TextAt(bill,"买后零钱",16,46,110,31,16,Subtle);
            var balance=TextAt(bill,"",128,46,inner-145,31,17,Subtle,false,TextAnchor.MiddleRight);
            int selected=2;
            Button(items,"取消购买袋数","取消",0,155,100,43,()=>{if(quantityCard==card)DismissQuantity();});
            var confirm=Button(items,"确认购买袋数","",108,155,inner-108,43,()=>
            {
                if(quantityCard!=card || !card || !card.gameObject.activeInHierarchy)return;
                if(game.Buy(crop,selected))return;
                Open(ScreenPanel.Market);
                Toast("可买袋数已变，请重新选择");
            },true,true);
            var submit=confirm.GetComponentInChildren<Text>();
            QuantityStepper(items,"购买袋数","袋","所选种子袋数","最多袋数",limit,FarmState.Side,count=>
            {
                selected=count;
                int cost=crop.buy*count;
                total.text=$"{cost} 枚";
                balance.text=$"{game.State.coins-cost} 枚";
                submit.text=$"买 {count} 袋";
            });
            FinishSheet(card,viewport,items,width,198);
        }
    }
}
