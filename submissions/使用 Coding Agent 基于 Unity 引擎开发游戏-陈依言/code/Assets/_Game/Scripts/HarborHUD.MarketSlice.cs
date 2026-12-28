using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal sealed partial class HarborHUD
    {
        RectTransform sliceNote;
        Text sliceHeading,sliceAction;
        Image sliceSeal;

        void BuildSliceNote()
        {
            sliceNote=Card(exploration,"早市便笺",new Vector2(0,1),new Vector2(32,-118),new Vector2(284,80),Paper);
            sliceNote.GetComponent<Image>().raycastTarget=false;
            var circle=Top(sliceNote,"印章",10,14,48,48);
            Surface(circle,Biscuit).raycastTarget=false;
            sliceSeal=Icon(circle,"radish",3,3,42);
            sliceHeading=TextAt(sliceNote,"",69,9,204,25,19,Ink,true);
            sliceAction=TextAt(sliceNote,"",69,35,209,35,16,Subtle);
            sliceAction.resizeTextForBestFit=true;
            sliceAction.resizeTextMaxSize=16;sliceAction.resizeTextMinSize=13;
        }

        void RefreshSliceNote()
        {
            var stage=game.SliceStage;
            string icon,action;
            switch(stage)
            {
                case MarketSliceStage.GatherRadishes:
                    icon="radish";action=$"靠近萝卜，按 E  {Mathf.Min(2,game.State.Item("radish").produce)}/2";break;
                case MarketSliceStage.PickPumpkin: icon="pumpkin";action="靠近熟南瓜，按 E";break;
                case MarketSliceStage.CookSoup: icon="radish_soup";action="去北边灶台按 E 煮清汤";break;
                case MarketSliceStage.Deliver: icon="crate";action="到早市木牌按 E 交货";break;
                case MarketSliceStage.Restock: icon="seed";action="去阿芦的摊位挑种子";break;
                case MarketSliceStage.PrepareBeds: icon="hoe";action="选锄头，翻一格空地";break;
                case MarketSliceStage.Replant:
                    bool equipped=game.Tool==GardenTool.Seed && game.HasSeed(game.Seed);
                    icon=equipped ? game.Seed.id+"_seed" : "seed";
                    action=equipped ? $"点空畦，播{game.Seed.name}种" : "在竹篮选种，再点空畦";
                    break;
                case MarketSliceStage.Water: icon="rowcan";action="选水壶，沿菜畦长按再松开";break;
                case MarketSliceStage.Enjoy: icon="home";action="回木屋休息，明早有雨";break;
                case MarketSliceStage.Dawn:
                    var (planted,grown,_)=game.SliceSownPlots();
                    icon="rain";
                    action=grown>0 ? $"{grown} / {planted} 格新种作物已萌芽" : "晨雨浇湿了新种的菜畦";
                    break;
                case MarketSliceStage.CheckTomorrow: icon="home";action="备料不足，明天有新订单";break;
                default:
                    sliceNote.gameObject.SetActive(false);
                    return;
            }
            sliceNote.gameObject.SetActive(true);
            sliceHeading.text=stage==MarketSliceStage.Dawn ? "夏日新畦" : game.SlicePaid ? "种下下一茬" : "汤摊补货";
            sliceAction.text=action;
            sliceSeal.sprite=IconSprite(icon,"pick");
        }
    }
}
