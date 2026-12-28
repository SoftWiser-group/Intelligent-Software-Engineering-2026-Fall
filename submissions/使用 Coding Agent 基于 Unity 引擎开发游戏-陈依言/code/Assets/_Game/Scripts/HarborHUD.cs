using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SproutHarbor
{
    internal enum ScreenPanel { None, Home, Market, Bag, Shipping, Kitchen, SceneLooks, Orders, Controls, ClearCrop, ShippingReceipt, Ranch, FishAlbum, Wardrobe, Workshop, Resident, Pasture, InsectJournal }

    internal sealed partial class HarborHUD
    {
        [Serializable]
        struct SheetRegion
        {
            public float x, y, w, h;
            public bool Fits(float width, float height) =>
                x >= 0 && y >= 0 && w > 0 && h > 0 && x + w <= width && y + h <= height;
        }

        static readonly Color Ink = Hex("38384f"), Subtle = Hex("655c69"), Paper = Hex("fff8e9");
        static readonly Color Biscuit = Hex("f4e6cf"), Plum = Hex("49415d"), Clay = Hex("a54d36");
        static readonly Color Apricot = Hex("e99b5a"), Marigold = Hex("ffdc88"), Quiet = Hex("d8cfc1");
        static readonly string[] ToolNames = { "锄头", "种子", "水壶", "收获", "钓竿" };
        static readonly string[] ToolIcons = { "hoe", "seed", "can", "pick", "rod" };
        static Sprite round;
        readonly HarborGame game;
        readonly Font font;
        readonly Canvas rootCanvas;
        readonly CanvasScaler scaler;
        readonly CanvasGroup inputGroup;
        int layoutWidth, layoutHeight, fieldWidth, fieldHeight;
        readonly RectTransform root, exploration, toastPanel, actionPrompt, marketNote, controls, belt;
        RectTransform takeoverHint, seasonStamp;
        CanvasGroup nightCover;
        Text dawnDate, dawnWeather;
        Image dawnIcon;
        readonly Text day, weatherLabel, clock, goalCount, coins, prompt, toast;
        int shownClock = -1;
        readonly Image weatherIcon, canIcon, seedIcon;
        int shownDay;
        bool shownRain;
        readonly RectTransform[] slots = new RectTransform[ToolNames.Length];
        readonly Image[] rims = new Image[ToolNames.Length], faces = new Image[ToolNames.Length];
        readonly Text[] toolNames = new Text[ToolNames.Length];
        readonly Dictionary<string, Sprite> icons = new();
        readonly RectTransform harvestReceipt;
        readonly CanvasGroup harvestOpacity;
        readonly Image harvestIcon;
        readonly Text harvestedName, harvestedGain;
        const float ReceiptSeconds = 2.25f;
        FarmProduct lastHarvest;
        int addedToBasket;
        float harvestAt;
        GameObject overlay;
        RectTransform quantityCard, sheetBehindQuantity;
        Coroutine toastTimer;
        float sheetScrollPosition;
        public ScreenPanel Panel { get; private set; }
        internal bool FixedSheetScaleForStudy { get; set; }
        static Color Hex(string hex) { ColorUtility.TryParseHtmlString("#" + hex, out var c); return c; }

        public HarborHUD(HarborGame game)
        {
            this.game = game;
            font = Font.CreateDynamicFontFromOSFont(new[] { "Microsoft YaHei", "Microsoft JhengHei", "Noto Sans CJK SC", "Arial" }, 24);
            if (!font) font = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");

            var hud = new GameObject("Harbor HUD", typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            root = (RectTransform)hud.transform;
            rootCanvas = hud.GetComponent<Canvas>(); rootCanvas.renderMode = RenderMode.ScreenSpaceOverlay; rootCanvas.sortingOrder = 10;
            scaler = hud.GetComponent<CanvasScaler>();
            inputGroup = hud.AddComponent<CanvasGroup>();
            FitField();
            if (!UnityEngine.Object.FindFirstObjectByType<EventSystem>()) new GameObject("Input", HarborGame.Flag("-harbor-check")?typeof(HarborValidationEventSystem):typeof(EventSystem), typeof(HarborInputModule));
            exploration = Fill(root, "Field HUD");

            var calendar = Card(exploration, "Calendar", new(0,1), new(32,-28), new(228,78), Paper);
            weatherIcon = Icon(calendar, "sun", 8, 10, 56);
            weatherIcon.name = "Today weather icon";
            weatherLabel = TextAt(calendar, "", 68, 7, 75, 26, 17, Subtle);
            clock = TextAt(calendar, "", 142, 7, 70, 26, 18, Ink, true, TextAnchor.MiddleRight);
            clock.name = "Farm clock";
            weatherLabel.name = "Today weather";
            day = TextAt(calendar, "", 68, 32, 150, 37, 26, Ink, true);
            day.resizeTextForBestFit=true;day.resizeTextMinSize=13;day.resizeTextMaxSize=26;

            calendar.GetComponent<Image>().raycastTarget = false;
            if(game.IsMarketSlice)BuildSliceNote();
            var purse = Card(exploration, "Purse", new(1,1), new(-28,-24), new(120,46), Paper);
            purse.GetComponent<Image>().raycastTarget = false;
            Icon(purse, "coin", 9, 6, 34);
            coins = TextAt(purse, "", 45, 2, 64, 42, 22, Ink, true);
            coins.resizeTextForBestFit = true;
            coins.resizeTextMinSize = 12;
            coins.resizeTextMaxSize = 22;

            var basket = Card(exploration, "竹篮", new(1,1), new(-158,-24), new(101,46), Paper);
            Icon(basket, "pick", 8, 7, 32);
            TextAt(basket, "竹篮", 43, 0, 54, 46, 20, Ink, true);
            Bind(basket, () => game.OpenFieldPanel(ScreenPanel.Bag));
            var looks = Card(exploration, "画风", new(1,1), new(-269,-24), new(78,46), Paper);
            TextAt(looks, "画风", 0, 0, 78, 46, 20, Ink, true, TextAnchor.MiddleCenter);
            Bind(looks, game.OpenLookMenu);

            marketNote = Card(exploration, "Market note", new(1,1), new(-28,-80), new(234,43), Paper);
            marketNote.GetComponent<Image>().raycastTarget = false;
            Icon(marketNote, "radish", 8, 5, 33);
            TextAt(marketNote, "送萝卜给阿芦", 45, 0, 126, 43, 19, Ink);
            goalCount = TextAt(marketNote, "", 170, 0, 51, 43, 19, Clay, true, TextAnchor.MiddleRight);

            harvestReceipt=Card(exploration,"Harvest receipt",new(1,1),new(-28,-132),new(154,44),Paper);
            harvestReceipt.GetComponent<Image>().raycastTarget=false;
            harvestOpacity=harvestReceipt.gameObject.AddComponent<CanvasGroup>();
            harvestOpacity.blocksRaycasts=false;
            harvestOpacity.interactable=false;
            var seal=Top(harvestReceipt,"Harvest seal",5,4,36,36);
            Surface(seal,Biscuit).raycastTarget=false;
            harvestIcon=Icon(seal,"radish",0,0,36);
            harvestedName=TextAt(harvestReceipt,"",48,0,75,44,18,Ink,true);
            harvestedName.name="Harvest item";
            harvestedGain=TextAt(harvestReceipt,"",115,0,40,44,19,Clay,true,TextAnchor.MiddleRight);
            harvestedGain.name="Harvest gain";
            harvestReceipt.gameObject.SetActive(false);

            belt = Card(exploration, "Tool pockets", new(.5f,0), new(0,8), new(12 + 110 * slots.Length,93), Biscuit);
            belt.GetComponent<Image>().raycastTarget = false;
            for (int i = 0; i < slots.Length; i++)
            {
                int which = i;
                var slot = Top(belt, ToolNames[i], 8 + i*110, 5, 105, 82);
                slots[i] = slot; rims[i] = Surface(slot, Quiet);
                var face = Top(slot, "Pocket", 3, 3, 99, 76);
                faces[i] = Surface(face, Paper); faces[i].raycastTarget = false;
                Bind(slot, () => game.SelectTool((GardenTool)which));
                TextAt(face, (i+1).ToString(), 7, 0, 18, 22, 14, Subtle, true);
                var toolIcon = Icon(face, ToolIcons[i], 27, -2, 50);
                if(i==(int)GardenTool.Water)canIcon=toolIcon;
                if(i==(int)GardenTool.Seed)seedIcon=toolIcon;
                toolNames[i] = TextAt(face, ToolNames[i], 1, 45, 97, 27, 17, Ink, true, TextAnchor.MiddleCenter);
            }
            controls = Card(exploration, "Controls", new(0,0), new(26,17), new(78,40), Paper);
            TextAt(controls, "操作", 0, 0, 78, 40, 19, Subtle, false, TextAnchor.MiddleCenter);
            Bind(controls, () => game.OpenFieldPanel(ScreenPanel.Controls));
            actionPrompt = Card(exploration, "Action prompt", new(.5f,0), new(0,106), new(425,34), Plum);
            actionPrompt.GetComponent<Image>().raycastTarget = false;
            prompt = TextAt(actionPrompt, "", 10, 0, 405, 34, 19, Paper, false, TextAnchor.MiddleCenter);
            actionPrompt.gameObject.SetActive(false);
            toastPanel = Card(root, "Feedback", new(.5f,1), new(0,-26), new(404,44), Ink);
            toastPanel.GetComponent<Image>().raycastTarget = false;
            toast = TextAt(toastPanel, "", 6, 0, 392, 46, 19, Paper, true, TextAnchor.MiddleCenter);
            toastPanel.gameObject.SetActive(false);
            Refresh();
        }

        internal void SetTakeoverHint(bool visible)
        {
            controls.gameObject.SetActive(!visible);
            if(visible && !takeoverHint)
            {
                takeoverHint=Card(root,"Take over",new(0,0),new(26,17),new(122,40),Plum);
                takeoverHint.GetComponent<Image>().raycastTarget=false;
                TextAt(takeoverHint,"Esc 接手",0,0,122,40,19,Paper,true,TextAnchor.MiddleCenter);
            }
            if(takeoverHint)takeoverHint.gameObject.SetActive(visible);
        }

        internal void BeginNight()
        {
            if (!nightCover)
            {
                var curtain = Fill(root, "Night curtain");
                var shade = curtain.gameObject.AddComponent<Image>();
                shade.color = Hex("292639");
                shade.raycastTarget = false;
                nightCover = curtain.gameObject.AddComponent<CanvasGroup>();

                seasonStamp = New(curtain, "Season at dawn");
                seasonStamp.anchorMin = seasonStamp.anchorMax = new Vector2(.5f, .5f);
                seasonStamp.sizeDelta = new Vector2(480, 206);
                var seal = Card(seasonStamp, "Dawn seal", new(.5f, 1), Vector2.zero, new(74, 74), Paper);
                seal.GetComponent<Image>().raycastTarget = false;
                dawnIcon = Icon(seal, "rain", 5, 5, 64);
                dawnDate = TextAt(seasonStamp, "", 0, 88, 480, 68, 48, Paper, true, TextAnchor.MiddleCenter);
                dawnDate.name = "Dawn date";
                dawnDate.resizeTextForBestFit = true;
                dawnDate.resizeTextMinSize = 30;
                dawnDate.resizeTextMaxSize = 48;
                dawnWeather = TextAt(seasonStamp, "", 0, 158, 480, 36, 22, Biscuit, false, TextAnchor.MiddleCenter);
                dawnWeather.name = "Dawn weather";
            }
            inputGroup.interactable = false;
            inputGroup.blocksRaycasts = false;
            seasonStamp.gameObject.SetActive(false);
            nightCover.alpha = 0f;
            nightCover.transform.SetAsLastSibling();
            nightCover.gameObject.SetActive(true);
        }

        internal void SetNightOpacity(float opacity) => nightCover.alpha = opacity;

        internal void ShowSeasonAtDawn(FarmCalendar.Date date)
        {
            dawnDate.text = date.Label;
            dawnWeather.text = date.WeatherLabel;
            dawnIcon.sprite = IconSprite(date.Rain ? "rain" : "sun", "sun");
            seasonStamp.gameObject.SetActive(true);
        }

        internal void EndNight()
        {
            nightCover.gameObject.SetActive(false);
            inputGroup.interactable = true;
            inputGroup.blocksRaycasts = true;
        }

        static Sprite Round()
        {
            if (round) return round;
            const int size=48; const float radius=20f;
            var t=new Texture2D(size,size,TextureFormat.RGBA32,false){filterMode=FilterMode.Bilinear,wrapMode=TextureWrapMode.Clamp};
            var pixels=new Color32[size*size];
            for(int y=0;y<size;y++)for(int x=0;x<size;x++){
                float dx=Mathf.Max(Mathf.Abs(x+.5f-size*.5f)-(size*.5f-radius),0);
                float dy=Mathf.Max(Mathf.Abs(y+.5f-size*.5f)-(size*.5f-radius),0);
                pixels[y*size+x]=new Color(1,1,1,Mathf.Clamp01(radius+.5f-Mathf.Sqrt(dx*dx+dy*dy)));
            }
            t.SetPixels32(pixels);t.Apply(false,true);
            round=Sprite.Create(t,new Rect(0,0,size,size),Vector2.one*.5f,100,0,SpriteMeshType.FullRect,new Vector4(21,21,21,21));
            return round;
        }
        static RectTransform New(RectTransform parent,string name)
        {
            var r=new GameObject(name,typeof(RectTransform)).GetComponent<RectTransform>();r.SetParent(parent,false);return r;
        }
        static RectTransform Fill(RectTransform parent,string name)
        {
            var r=New(parent,name);r.anchorMin=Vector2.zero;r.anchorMax=Vector2.one;r.offsetMin=r.offsetMax=Vector2.zero;return r;
        }
        static RectTransform Top(RectTransform parent,string name,float x,float y,float w,float h)
        {
            var r=New(parent,name);r.anchorMin=r.anchorMax=r.pivot=new(0,1);r.anchoredPosition=new(x,-y);r.sizeDelta=new(w,h);return r;
        }
        static RectTransform Card(RectTransform parent,string name,Vector2 anchor,Vector2 at,Vector2 size,Color color)
        {
            var r=New(parent,name);r.anchorMin=r.anchorMax=r.pivot=anchor;r.anchoredPosition=at;r.sizeDelta=size;Surface(r,color);return r;
        }
        static Image Surface(RectTransform p,Color color)
        {
            var im=p.gameObject.AddComponent<Image>();im.sprite=Round();im.type=Image.Type.Sliced;im.color=color;return im;
        }
        static void Dot(RectTransform p,string name,float x,float y,int size,Color color)
        {
            var graphic=Surface(Top(p,name,x,y,size,size),color);graphic.type=Image.Type.Simple;graphic.raycastTarget=false;
        }
        Text TextAt(RectTransform p,string value,float x,float y,float w,float h,int px,Color color,bool bold=false,TextAnchor align=TextAnchor.MiddleLeft)
        {
            var t=Top(p,"Label",x,y,w,h).gameObject.AddComponent<Text>();t.font=font;t.fontSize=px;t.color=color;t.text=value;t.alignment=align;t.raycastTarget=false;
            t.fontStyle=bold?FontStyle.Bold:FontStyle.Normal;t.horizontalOverflow=HorizontalWrapMode.Wrap;t.verticalOverflow=VerticalWrapMode.Truncate;return t;
        }
        Sprite IconSprite(string key,string fallback)
        {
            if (icons.TryGetValue(key,out var sprite)) return sprite;
            var tex=Resources.Load<Texture2D>("Interface/"+key);
            if (!tex) tex=Resources.Load<Texture2D>("Interface/"+fallback);
            if (!tex) return null;
            sprite=Sprite.Create(tex,new Rect(0,0,tex.width,tex.height),Vector2.one*.5f,100,0,SpriteMeshType.FullRect);
            sprite.name=tex.name;
            icons[key]=sprite;
            return sprite;
        }
        Image Icon(RectTransform p,string key,float x,float y,float size,string fallback="pick")
        {
            var im=Top(p,key,x,y,size,size).gameObject.AddComponent<Image>();
            im.sprite=IconSprite(key,fallback);im.enabled=im.sprite!=null;
            im.preserveAspect=true;im.raycastTarget=false;
            return im;
        }
        static void Bind(RectTransform rt,Action action,bool enabled=true)
        {
            var b=rt.gameObject.AddComponent<Button>();b.targetGraphic=rt.GetComponent<Image>();b.interactable=enabled;b.onClick.AddListener(()=>action());
            var c=b.colors;c.highlightedColor=new Color(1f,.94f,.78f);c.pressedColor=new Color(.96f,.81f,.65f);
            c.selectedColor=c.highlightedColor;c.disabledColor=Color.white;b.colors=c;
        }
        Button Button(RectTransform p,string name,string caption,float x,float y,float w,float h,Action act,bool enabled=true,bool primary=false,Color? fill=null)
        {
            var r=Top(p,name,x,y,w,h);Surface(r,!enabled?Quiet:fill??(primary?Marigold:Biscuit));Bind(r,act,enabled);
            TextAt(r,caption,9,1,w-18,h-2,18,enabled?Ink:Subtle,true,TextAnchor.MiddleCenter);
            return r.GetComponent<Button>();
        }
        internal void RefreshClock()
        {
            int minute = FarmClock.DisplayMinute(game.State.minutesSinceDawn);
            if (shownClock == minute) return;
            shownClock = minute;
            clock.text = $"{minute / 60:00}:{minute % 60:00}";
        }

        public void Refresh()
        {
            RefreshClock();
            var f=game.State;
            if (shownDay!=f.day || shownRain!=f.IsRainy)
            {
                shownDay=f.day;shownRain=f.IsRainy;
                var date=FarmCalendar.On(f.day);
                day.text=date.Label;
                weatherLabel.text=date.WeatherLabel;
                weatherIcon.sprite=IconSprite(shownRain?"rain":"sun","sun");
            }
            if(game.IsMarketSlice)RefreshSliceNote();
            coins.text=f.coins.ToString();
            ShowGardenPlacement(game.PlacingGarden);
            bool delivering = f.deliveryDay == 0 && !game.InsideCottage;
            marketNote.gameObject.SetActive(delivering);
            if (delivering) goalCount.text = $"{Mathf.Min(3,f.Item("radish").produce)} / 3";
            for(int i=0;i<slots.Length;i++){
                bool active=i==(int)game.Tool;rims[i].color=active?Clay:Quiet;faces[i].color=active?Marigold:Paper;
                slots[i].anchoredPosition=new(8+i*110,active?2:-5);toolNames[i].color=active?Clay:Ink;
            }
            toolNames[(int)GardenTool.Seed].text=game.Seed.name+"种";
            toolNames[(int)GardenTool.Water].text=f.HasRowCan?"长嘴水壶":"水壶";
            seedIcon.sprite=PacketIcon(game.Seed);
            canIcon.sprite=IconSprite(f.HasRowCan?"rowcan":"can","can");
        }
        public void Tick(string context)
        {
            if (fieldWidth != Screen.width || fieldHeight != Screen.height) FitField();
            if(harvestReceipt.gameObject.activeSelf)
            {
                float left=ReceiptSeconds-(Time.unscaledTime-harvestAt);
                if(left<=0) ClearHarvestReceipt();
                else if(left<.22f) harvestOpacity.alpha=left/.22f;
            }
            bool visible = !string.IsNullOrEmpty(context);
            if (actionPrompt.gameObject.activeSelf != visible) actionPrompt.gameObject.SetActive(visible);
            if (!visible || prompt.text == context) return;
            prompt.text = context;
            float width = Mathf.Clamp(Mathf.Ceil(prompt.preferredWidth) + 30, 102, 480);
            actionPrompt.sizeDelta = new(width, 34);
            prompt.rectTransform.sizeDelta = new(width-20, 34);
        }
        public void Harvested(FarmProduct crop,int added)
        {
            if(crop==null || added<=0)return;
            ClearToast();
            float now=Time.unscaledTime;
            addedToBasket=lastHarvest==crop && now-harvestAt<ReceiptSeconds ? addedToBasket+added : added;
            harvestAt=now;
            lastHarvest=crop;
            harvestIcon.sprite=IconSprite(crop.id,"pick");
            harvestedName.text=crop.name;
            harvestedGain.text="+"+addedToBasket;
            float nameWidth=Mathf.Max(48,Mathf.Ceil(harvestedName.preferredWidth)+3);
            float countWidth=Mathf.Max(27,Mathf.Ceil(harvestedGain.preferredWidth)+3);
            harvestedName.rectTransform.sizeDelta=new(nameWidth,44);
            harvestedGain.rectTransform.anchoredPosition=new(58+nameWidth,0);
            harvestedGain.rectTransform.sizeDelta=new(countWidth,44);
            harvestReceipt.sizeDelta=new(69+nameWidth+countWidth,44);
            harvestReceipt.anchoredPosition=new(-28,marketNote.gameObject.activeSelf?-132:-80);
            harvestOpacity.alpha=1;
            harvestReceipt.gameObject.SetActive(true);
        }
        internal void ClearHarvestReceipt()
        {
            lastHarvest=null;
            harvestReceipt.gameObject.SetActive(false);
        }

        internal void ClearToast()
        {
            if(toastTimer!=null){game.StopCoroutine(toastTimer);toastTimer=null;}
            toastPanel.gameObject.SetActive(false);
        }
        public void Toast(string value)
        {
            ClearHarvestReceipt();
            if (toastTimer!=null) game.StopCoroutine(toastTimer);
            toast.text=value;
            float width=Mathf.Clamp(Mathf.Ceil(toast.preferredWidth)+32,100,328);
            float height=toast.preferredWidth>width-20 ? 64 : 43;
            toastPanel.sizeDelta=new(width,height);
            toast.rectTransform.anchoredPosition=new(10,-1);
            toast.rectTransform.sizeDelta=new(width-20,height-2);
            toastPanel.SetAsLastSibling();
            toastPanel.gameObject.SetActive(true);
            toastTimer=game.StartCoroutine(DismissToast());
        }
        IEnumerator DismissToast(){yield return new WaitForSecondsRealtime(1.85f);toastPanel.gameObject.SetActive(false);toastTimer=null;}
        float FieldScale => Mathf.Sqrt((Screen.width/1600f)*(Screen.height/900f));
        void FitField()
        {
            fieldWidth = Screen.width;
            fieldHeight = Screen.height;
            float fit = Mathf.Min(fieldWidth/850f, fieldHeight/440f);
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ConstantPixelSize;
            scaler.scaleFactor = Mathf.Max(.1f, Mathf.Min(fit, Mathf.Max(.62f, FieldScale)));
            rootCanvas.scaleFactor = scaler.scaleFactor;
        }
        void ControlsSheet()
        {
            const float width=360, rowHeight=36;
            var sheet=BeginSheet(ScreenPanel.Controls, "操作", "hoe", width);
            var items=List(sheet, width, out var viewport);
            int row=0;
            void Shortcut(string key, string action)
            {
                float top=row++*rowHeight;
                var keycap=Top(items, key, 0, top+2, 126, 31);
                Surface(keycap, Biscuit).raycastTarget=false;
                TextAt(keycap,key,0,0,126,31,18,Ink,true,TextAnchor.MiddleCenter);
                TextAt(items,action,151,top,158,rowHeight,19,Ink);
            }
            Shortcut("WASD","移动");
            Shortcut("Shift","奔跑");
            Shortcut("1–5","选择工具");
            Shortcut("左键 / 空格","使用农具");
            if(game.State.HasRowCan)Shortcut("长按左键 / 空格","直线浇水");
            Shortcut("E","互动 / 徒手采收");
            Shortcut("F","捕虫");
            Shortcut("B","竹篮");
            Shortcut("滚轮","拉近 / 拉远");
            float soundY = row * rowHeight + 8;
            const float switchWidth = (width - 50) * .5f;
            void SoundSwitch(string name, string label, float x, bool enabled, Action toggle)
            {
                var button = Top(items, name, x, soundY, switchWidth, 42);
                Surface(button, Biscuit);
                TextAt(button, label, 10, 0, 98, 42, 19, Ink, true);
                var badge = Top(button, label + "状态", switchWidth - 45, 6, 38, 30);
                Surface(badge, enabled ? Marigold : Paper).raycastTarget = false;
                TextAt(badge, enabled ? "开" : "关", 0, 0, 38, 30, 17, Ink, true, TextAnchor.MiddleCenter);
                Bind(button, toggle);
            }
            var audio = game.World.Sound;
            SoundSwitch("切换音效", "操作音效", 0, audio.EffectsEnabled, game.ToggleSoundEffects);
            SoundSwitch("切换环境声", "环境声", switchWidth + 10, audio.AmbienceEnabled, game.ToggleAmbience);
            FinishSheet(sheet, viewport, items, width, soundY + 42);
        }
        public void ResizeSheetIfNeeded()
        {
            if(Panel!=ScreenPanel.None && (layoutWidth!=Screen.width || layoutHeight!=Screen.height))Open(Panel);
        }
        public void Back()
        {
            if (DismissQuantity()) return;
            if (Panel == ScreenPanel.ShippingReceipt) Open(receiptSource);
            else if (Panel == ScreenPanel.Wardrobe) Open(ScreenPanel.Home);
            else if (Panel == ScreenPanel.InsectJournal) Open(ScreenPanel.Bag);
            else Close();
        }
        public void Close()=>Close(false);
        void Close(bool preserveRemoval)
        {
            ClearHarvestReceipt();
            DismissQuantity();
            if(!preserveRemoval)game.CancelClearCrop();
            if(overlay){overlay.SetActive(false);UnityEngine.Object.Destroy(overlay);overlay=null;}
            Panel=ScreenPanel.None;
            ClearToast();
            FitField();
            exploration.gameObject.SetActive(true);
            if(game.IsMarketSlice)RefreshSliceNote();
        }

        RectTransform BeginSheet(ScreenPanel tab,string title,string icon,float width)
        {
            DismissQuantity();
            var previousScroll = overlay && Panel == tab ? overlay.GetComponentInChildren<ScrollRect>() : null;
            sheetScrollPosition = previousScroll ? previousScroll.verticalNormalizedPosition : 1f;
            Close(tab==ScreenPanel.ClearCrop);Panel=tab;exploration.gameObject.SetActive(false);
            var shade=Fill(root,"Dialog backdrop");shade.gameObject.AddComponent<Image>().color=new Color(.15f,.13f,.21f,tab==ScreenPanel.SceneLooks?.04f:.26f);overlay=shade.gameObject;
            if(takeoverHint && takeoverHint.gameObject.activeSelf)takeoverHint.SetAsLastSibling();
            bool left=tab==ScreenPanel.Market||tab==ScreenPanel.Home||tab==ScreenPanel.Kitchen||tab==ScreenPanel.SceneLooks||tab==ScreenPanel.Orders||tab==ScreenPanel.FishAlbum||tab==ScreenPanel.Wardrobe||tab==ScreenPanel.Workshop||tab==ScreenPanel.Resident||tab==ScreenPanel.Pasture
                || (tab==ScreenPanel.ShippingReceipt && receiptSource==ScreenPanel.Home);
            bool wallet=tab==ScreenPanel.Market||tab==ScreenPanel.Bag;
            layoutWidth=Screen.width;layoutHeight=Screen.height;
            float widthCap=layoutWidth/(width+(left?64f:24f));
            float density=FixedSheetScaleForStudy?FieldScale:Mathf.Min(widthCap,Mathf.Max(.75f,FieldScale));
            // Dynamic uGUI fonts rasterize at the root canvas density.
            scaler.uiScaleMode=CanvasScaler.ScaleMode.ConstantPixelSize;
            scaler.scaleFactor=density;
            rootCanvas.scaleFactor=density;
            var anchor=left?new Vector2(0,.45f):new Vector2(.5f,.5f);
            var sheet=Card(shade,title,anchor,left?new Vector2(42,0):Vector2.zero,new(width,240),Paper);
            Dot(sheet,"Portrait background",22,17,56,Marigold);Icon(sheet,icon,25,20,50);
            TextAt(sheet,title,92,16,wallet?width-259:width-164,54,29,Ink,true);
            if(wallet){
                Icon(sheet,"coin",width-168,30,27);
                var amount=TextAt(sheet,game.State.coins.ToString(),width-136,24,74,38,19,Ink,true);
                amount.resizeTextForBestFit=true;amount.resizeTextMinSize=11;amount.resizeTextMaxSize=19;
            }
            var close=Top(sheet,"Close",width-60,23,36,36);Surface(close,Biscuit);Bind(close,Close);
            TextAt(close,"×",0,0,36,34,25,Ink,true,TextAnchor.MiddleCenter);
            return sheet;
        }
        static RectTransform List(RectTransform sheet,float width,out RectTransform viewport,float top=84)
        {
            viewport=Top(sheet,"Choices",20,top,width-40,1);viewport.gameObject.AddComponent<RectMask2D>();
            return Top(viewport,"Items",0,0,width-40,1);
        }
        void FinishSheet(RectTransform sheet,RectTransform viewport,RectTransform list,float width,float listHeight,
            string returnLabel=null, ScreenPanel returnPanel=ScreenPanel.None)
        {
            float top=-viewport.anchoredPosition.y;
            float bottom=returnLabel!=null ? 63f : 20f;
            float visible=Mathf.Min(listHeight,Mathf.Max(90,Mathf.Min(420,Screen.height/rootCanvas.scaleFactor-top-bottom-60)));
            list.sizeDelta=new(width-40,listHeight);viewport.sizeDelta=new(width-40,visible);
            ScrollRect scroll = null;
            if(listHeight>visible){
                viewport.gameObject.AddComponent<Image>().color=Color.clear;
                var track=Top(sheet,"滚动条",width-17,top,8,visible);
                Surface(track,Quiet);
                var thumb=Fill(track,"滑块");
                var fill=Surface(thumb,Subtle);
                var bar=track.gameObject.AddComponent<Scrollbar>();
                bar.direction=Scrollbar.Direction.BottomToTop;bar.handleRect=thumb;bar.targetGraphic=fill;
                scroll=viewport.gameObject.AddComponent<ScrollRect>();scroll.viewport=viewport;scroll.content=list;
                scroll.verticalScrollbar=bar;
                scroll.horizontal=false;scroll.vertical=true;scroll.movementType=ScrollRect.MovementType.Clamped;scroll.scrollSensitivity=32;
            }
            if(returnLabel!=null)
                Button(sheet,returnLabel,returnLabel,20,top+visible+9,width-40,39,()=>Open(returnPanel));
            sheet.sizeDelta=new(width,top+visible+bottom);
            if (scroll && sheetScrollPosition < 1f) scroll.verticalNormalizedPosition = sheetScrollPosition;
        }
        public void Open(ScreenPanel tab)
        {
            var f=game.State;
            if(tab==ScreenPanel.ClearCrop){ClearCropSheet();return;}
            if(tab==ScreenPanel.Controls){ControlsSheet();return;}
            if(tab==ScreenPanel.SceneLooks){LookSheet();return;}
            if(tab==ScreenPanel.Shipping){ShippingSheet();return;}
            if(tab==ScreenPanel.ShippingReceipt){ShippingReceiptSheet();return;}
            if(tab==ScreenPanel.Orders && f.TodayOrder!=null){OrderSheet();return;}
            if(tab==ScreenPanel.Kitchen){KitchenSheet();return;}
            if(tab==ScreenPanel.Ranch){RanchSheet();return;}
            if(tab==ScreenPanel.FishAlbum){FishAlbumSheet();return;}
            if(tab==ScreenPanel.InsectJournal){InsectJournalSheet();return;}
            if(tab==ScreenPanel.Wardrobe){WardrobeSheet();return;}
            if(tab==ScreenPanel.Workshop){WorkshopSheet();return;}
            if(tab==ScreenPanel.Resident){ResidentSheet();return;}
            if(tab==ScreenPanel.Pasture){PastureSheet();return;}
            const float width=480;
            string title,icon;
            switch(tab){
                case ScreenPanel.Home: title="河畔小屋";icon="home";break;
                case ScreenPanel.Market: title="阿芦的摊子";icon="aru";break;
                case ScreenPanel.Bag: title="随身竹篮";icon="pick";break;
                default:Close();return;
            }
            var sheet=BeginSheet(tab,title,icon,width);
            float top=84;
            if(tab==ScreenPanel.Market && !f.Open){
                string request=f.deliveryDay>0?"明早河边见！":"我想开个早摊。能帮我带三颗小萝卜吗？";
                TextAt(sheet,request,27,77,width-54,32,18,Subtle);
                top=117;
            }
            var items=List(sheet,width,out var viewport,tab==ScreenPanel.Home?142:top);
            int row=0;float buttonWidth=width-40;
            void Add(string caption,Action callback,bool enabled=true,bool primary=false){
                Button(items,caption,caption,0,row*47,buttonWidth,42,callback,enabled,primary);row++;
            }
            if(tab==ScreenPanel.Home)
            {
                var tomorrow = FarmCalendar.Tomorrow(f.day);
                int dryBeds = f.DryGrowingBeds();
                float forecastWidth = dryBeds == 0 ? buttonWidth : buttonWidth * .54f;
                var forecast = Top(sheet, "Tomorrow forecast", 20, 82, forecastWidth, 48);
                Surface(forecast, tomorrow.Rain ? Hex("e1ebed") : Hex("f8ecd5"));
                Icon(forecast, tomorrow.Rain ? "rain" : "sun", 8, 2, 44);
                var titleText = TextAt(forecast, "明日" + tomorrow.WeatherLabel, 62, 0, forecastWidth - 74, 48, 20, Ink, true);
                titleText.name = "Forecast title";
                if (dryBeds > 0)
                {
                    var dry = Top(sheet, "Water before bed", 28 + forecastWidth, 82, buttonWidth - forecastWidth - 8, 48);
                    Surface(dry, Hex("f6e1c8"));
                    Icon(dry, "can", 7, 4, 40);
                    var label = TextAt(dry, $"{dryBeds} 畦待浇", 52, 0, dry.sizeDelta.x - 60, 48, 19, Clay, true);
                    label.name = "Dry beds tonight";
                }
                if (!game.InsideCottage) Add("进屋", game.EnterCottage);
                Add("休息到明天",game.Rest,f.day<int.MaxValue,true);
                Add("换衣",game.OpenWardrobe);
                if (f.shipping.LastReceipt != null)
                    ReceiptLink(items,ScreenPanel.Home,0,row++*47,buttonWidth);
                if (f.TomorrowOrder!=null)
                {
                    var orderNote=Top(items,"明日早市订单",0,row++*47,buttonWidth,42);
                    Icon(orderNote,"aru",5,5,32);
                    TextAt(orderNote,"明日早市",45,0,104,42,17,Subtle);
                    TextAt(orderNote,f.TomorrowOrder.title,153,0,buttonWidth-163,42,18,Ink,true,TextAnchor.MiddleRight);
                }
            }
            if(tab==ScreenPanel.Market){
                if(f.Open){
                    var order = Top(items,"今日订单",0,row++*47,buttonWidth,42);
                    Surface(order,Marigold);
                    Icon(order,"aru",9,3,36);
                    TextAt(order,"今日订单",55,0,110,42,19,Ink,true);
                    TextAt(order,f.OrderDone?"已交付":f.TodayOrder.title,175,0,buttonWidth-191,42,17,Subtle,false,TextAnchor.MiddleRight);
                    Bind(order,()=>Open(ScreenPanel.Orders));
                }
                if(f.deliveryDay==0)Add($"交付小萝卜    {f.Item("radish").produce} / 3",game.HandIn,f.Item("radish").produce>=3,true);
                foreach(var c in f.crops){
                    if(!f.SeedAvailable(c))continue;
                    SeedOffer(items,sheet,c,buttonWidth,row++*47);
                }
                if(f.Open)
                    OfferRow(items,"购买小喷灌器","小喷灌器","sprinkler","次日起晨浇相邻四格",
                        FarmState.SprinklerPrice,f.CanBuySprinkler,game.BuySprinkler,buttonWidth,row++*47);
                if(f.Open && !f.HasRowCan)
                    OfferRow(items,"改装长嘴水壶","长嘴水壶","rowcan","长按沿直线浇三格",
                        FarmState.RowCanPrice,f.CanBuyRowCan,game.BuyRowCan,buttonWidth,row++*47);
                row = GardenOffers(items, row, buttonWidth);
                foreach(var c in f.products)if(f.Item(c.id).produce>0)Add($"卖出一个{c.name}    +{c.sell} 枚",()=>game.Sell(c),f.CanSell(c));
                if(f.NeedsSeedSupply)Add("领三袋"+f.fieldCrops[0].name+"种",game.Refill);
            }
            if(tab==ScreenPanel.Bag){
                if(f.TrackedOrder is MarketOrder order)
                    row = TrackedOrderSlip(sheet,items,order,f.TrackedOrderDay,buttonWidth);
                Add("昆虫图鉴", () => Open(ScreenPanel.InsectJournal));
                foreach(var product in f.products){
                    var stock=f.Item(product.id);
                    if(product is Crop c && f.SeedAvailable(c)){
                        var entry=Top(items,c.id,0,row++*47,buttonWidth,42);
                        Surface(entry,Biscuit);
                        Icon(entry,c.id,7,3,36);
                        TextAt(entry,c.name,53,0,106,42,18,Ink,true);
                        TextAt(entry,$"种子 {stock.seeds}　收成 {stock.produce}",154,0,177,42,16,Subtle);
                        if (!game.InsideCottage)
                            Button(entry,"选用"+c.name+"种",game.Seed==c && game.Tool==GardenTool.Seed?"已选":"选用",buttonWidth-101,2,97,38,()=>game.EquipSeed(c),stock.seeds>0);
                    }
                    else if(stock.produce>0){
                        var entry=Top(items,product.name,0,row++*47,buttonWidth,42);
                        Surface(entry,Biscuit);
                        Icon(entry,product.id,8,3,36);
                        TextAt(entry,product.name,54,0,buttonWidth-180,42,18,Ink,true);
                        TextAt(entry,$"× {stock.produce}",buttonWidth-127,0,115,42,17,Subtle,false,TextAnchor.MiddleRight);
                    }
                }
                if(f.SprinklersInBag>0){
                    var gear=Top(items,"安装小喷灌器",0,row++*47,buttonWidth,42);
                    Surface(gear,Biscuit);
                    Icon(gear,"sprinkler",8,5,32,"can");
                    TextAt(gear,"小喷灌器",49,0,140,42,18,Ink,true);
                    TextAt(gear,$"× {f.SprinklersInBag}",197,0,75,42,17,Subtle);
                    if (!game.InsideCottage)
                    {
                        TextAt(gear,"安装",buttonWidth-83,0,67,42,18,Clay,true,TextAnchor.MiddleRight);
                        Bind(gear,game.StartSprinklerPlacement);
                    }
                }
                row = GardenRows(items, row, buttonWidth);
            }
            float contentHeight = row * 47;
            if (tab == ScreenPanel.Bag || (tab == ScreenPanel.Market && f.Open))
            {
                foreach (var recipe in f.recipes)
                {
                    if (f.DishCount(recipe.id) == 0) continue;
                    contentHeight = DishRow(items, recipe, buttonWidth, contentHeight, tab == ScreenPanel.Market);
                }
            }
            FinishSheet(sheet,viewport,items,width,Mathf.Max(0,contentHeight-5));
            if(toastPanel.gameObject.activeSelf)toastPanel.SetAsLastSibling();
        }
        void OfferRow(RectTransform list,string id,string title,string icon,string detail,int price,bool available,Action buy,float width,float top)
        {
            var row=Top(list,id,0,top,width,42);
            Surface(row,available?Biscuit:Quiet);
            Bind(row,buy,available);
            Icon(row,icon,8,5,32,"can");
            TextAt(row,title,48,0,110,42,19,Ink,true);
            if (!string.IsNullOrEmpty(detail)) TextAt(row, detail, 160, 0, width - 245, 42, 16, Subtle);
            TextAt(row,$"{price} 枚",width-85,0,72,42,18,Ink,true,TextAnchor.MiddleRight);
        }

        void ClearCropSheet()
        {
            var crop=game.RemovalCrop;
            if(crop==null){Close();return;}
            const float width=430;
            var sheet=BeginSheet(ScreenPanel.ClearCrop,"移除这株"+crop.name+"？",crop.id,width);
            var items=List(sheet,width,out var viewport);
            float half=(width-50)*.5f;
            Button(items,"留着","留着",0,0,half,44,Close,true,true);
            Button(items,"移除","移除",half+10,0,half,44,()=>
            {
                if(sheet && sheet.gameObject.activeInHierarchy)game.ConfirmClearCrop();
            });
            FinishSheet(sheet,viewport,items,width,44);
        }

        void RecordOrder(RectTransform sheet, int dueDay, string id, bool track)
        {
            if(sheet && sheet.gameObject.activeInHierarchy)game.SetOrderTracked(dueDay,id,track);
        }

        int TrackedOrderSlip(RectTransform sheet, RectTransform list, MarketOrder order, int dueDay, float width)
        {
            var farm = game.State;
            // The slip shares the basket's row grid, so its contents scroll with the inventory.
            int rows = 2 + order.needs.Length;
            var slip = Top(list,"随身采购笺",0,0,width,rows*47-5);
            Surface(slip,Hex("f5e3d4"));
            string heading = dueDay!=farm.day ? "明日采购笺" : farm.CanFillOrder ? "今日采购笺 · 可去早市交付" : "今日采购笺";
            TextAt(slip,heading,15,6,width-140,31,17,Clay,true).name="采购日期";
            var clear = Top(slip,"取消记录",width-103,6,90,36);
            Surface(clear,Paper);
            Bind(clear,()=>RecordOrder(sheet,dueDay,order.id,false));
            TextAt(clear,"取消记录",0,0,90,36,16,Subtle,false,TextAnchor.MiddleCenter);
            TextAt(slip,order.title,15,38,width-158,40,23,Ink,true);
            Icon(slip,"coin",width-132,47,24);
            var reward = TextAt(slip,$"报酬 {order.reward} 枚",width-104,42,90,34,17,Clay,true,TextAnchor.MiddleRight);
            reward.name = "采购报酬";

            float top = 82;
            foreach(var line in order.needs)
            {
                var entry = Top(slip,"采购进度-"+line.id,10,top,width-20,41);
                Surface(entry,Paper);
                Icon(entry,line.id,8,4,32);
                TextAt(entry,$"{farm.OrderItemName(line.id)}  × {line.count}",49,0,width-192,41,18,Ink);
                int missing = farm.MissingForOrderLine(line);
                var progress = TextAt(entry,missing>0?$"还差 {missing}":"已备齐",width-137,0,105,41,17,
                    missing>0?Clay:Subtle,missing>0,TextAnchor.MiddleRight);
                progress.name = "所缺-"+line.id;
                top += 47;
            }
            var nextDish = Array.Find(order.needs,line =>
                farm.FindRecipe(line.id) != null && farm.MissingForOrderLine(line) > 0);
            if (nextDish != null)
            {
                var gaps = farm.OrderIngredientGaps(order);
                string hint = $"可去灶台做{farm.OrderItemName(nextDish.id)}";
                if (gaps.Count > 0)
                {
                    var names = new string[gaps.Count];
                    for (int i=0; i<gaps.Count; i++) names[i] = $"{gaps[i].crop.name} ×{gaps[i].missing}";
                    hint = "备料还差　" + string.Join("、",names);
                }
                var prep = TextAt(slip,hint,16,top,width-32,34,17,Clay);
                prep.name = "采购备料";
                float height = Mathf.Max(34,prep.preferredHeight+6);
                prep.rectTransform.sizeDelta = new(width-32,height);
                rows += Mathf.CeilToInt(height/47);
                slip.sizeDelta = new(width,rows*47-5);
            }
            return rows;
        }

        void OrderSheet()
        {
            const float width = 504;
            const float inner = width - 40;
            var farm = game.State;
            var today = farm.DeliveredOrderToday ?? farm.TodayOrder;
            var sheet = BeginSheet(ScreenPanel.Orders,"阿芦的采购笺","aru",width);
            TextAt(sheet,today.title,26,80,width-205,38,24,Ink,true);
            Icon(sheet,"coin",width-159,84,30);
            string rewardLabel = farm.OrderPaymentToday > 0 ? $"已收 {farm.OrderPaymentToday} 枚" : $"报酬 {today.reward} 枚";
            TextAt(sheet,rewardLabel,width-125,80,108,38,18,Clay,true).name = "订单款项";
            var items = List(sheet,width,out var viewport,126);
            float y = 0;
            foreach (var line in today.needs)
            {
                var entry = Top(items,line.id,0,y,inner,48);
                Surface(entry,Biscuit);
                Icon(entry,line.id,9,4,40);
                TextAt(entry,farm.OrderItemName(line.id),61,0,inner-252,48,19,Ink,true);
                int stock = farm.OrderStock(line.id);
                TextAt(entry,farm.OrderDone ? $"× {line.count}" : $"篮中 {stock}　/　需 {line.count}",inner-190,0,175,48,17,
                    stock < line.count && !farm.OrderDone ? Clay : Subtle,false,TextAnchor.MiddleRight);
                y += 53;
            }
            float deliveryWidth = farm.OrderDone ? inner : inner-152;
            Button(items,"交付今日订单",farm.OrderDone?"今日已交付":"交付今日订单",0,y+3,deliveryWidth,44,
                game.DeliverOrder,farm.CanFillOrder,true);
            int todayDay = farm.day;
            if (!farm.OrderDone)
            {
                bool tracked = farm.IsTrackingOrderOn(todayDay);
                Button(items,tracked?"取消记录":"记下采购笺",tracked?"取消记录":"记到竹篮",deliveryWidth+8,y+3,144,44,
                    ()=>RecordOrder(sheet,todayDay,today.id,!tracked));
            }
            y += 60;
            if(farm.TomorrowOrder is MarketOrder tomorrow)
            {
                int tomorrowDay = todayDay+1;
                bool tracked = farm.IsTrackingOrderOn(tomorrowDay);
                float previewHeight = 84 + 30 * tomorrow.needs.Length;
                var preview = Top(items,"明日预告",0,y,inner,previewHeight);
                Surface(preview,Hex("f3e7d1"));
                Dot(preview,"花瓣",14,15,12,Apricot);
                Dot(preview,"花瓣",22,15,12,Apricot);
                Dot(preview,"花瓣",18,21,12,Apricot);
                Dot(preview,"花蕊",20,19,7,Marigold);
                TextAt(preview,"明日早市",43,6,100,32,17,Subtle,true);
                TextAt(preview,tomorrow.title,145,6,inner-159,32,19,Ink,true,TextAnchor.MiddleRight);
                float offset = 38;
                foreach (var line in tomorrow.needs)
                {
                    Icon(preview,line.id,17,offset,28);
                    TextAt(preview,farm.OrderItemName(line.id),55,offset,inner-160,29,16,Ink);
                    TextAt(preview,$"× {line.count}",inner-95,offset,80,29,16,Subtle,true,TextAnchor.MiddleRight);
                    offset += 30;
                }
                Button(preview,tracked?"取消明日记录":"记下明日订单",tracked?"取消记录":"记到竹篮",
                    inner-137,offset+2,121,36,()=>RecordOrder(sheet,tomorrowDay,tomorrow.id,!tracked), fill:Paper);
                y+=previewHeight;
            }
            FinishSheet(sheet,viewport,items,width,y,"返回早市",ScreenPanel.Market);
            if(toastPanel.gameObject.activeSelf)toastPanel.SetAsLastSibling();
        }

        void LookSheet()
        {
            const float width=400;
            var sheet=BeginSheet(ScreenPanel.SceneLooks,"画面风格","sun",width);
            var items=List(sheet,width,out var viewport);
            float y=0;
            foreach(var profile in HarborSceneLooks.All)
            {
                bool selected=HarborLighting.Stylized && profile.id==HarborSceneLooks.Current.id;
                const float lookHeight=46;
                var row=Top(items,"画风-"+profile.id,0,y,width-40,lookHeight);
                Surface(row,selected?Marigold:Biscuit);
                TextAt(row,profile.label,16,0,width-142,lookHeight,20,Ink,true);
                if(selected)TextAt(row,"已选",width-117,0,59,lookHeight,16,Clay,true,TextAnchor.MiddleRight);
                Bind(row,()=>game.SelectSceneLook(profile.id));
                y+=lookHeight+6;
            }
            Button(items, "恢复精细画质", "恢复精细画质", 0, y+6, width-40, 42, game.RestoreDetailedRendering, fill:Paper);
            y += 52;

            var fade=Top(items,"前景淡出",0,y+6,width-40,46);
            Surface(fade,Biscuit);
            TextAt(fade,"前景淡出",16,0,230,46,19,Ink,true);
            bool active=game.World.Foreground.Enabled;
            var state=Top(fade,"淡出状态",width-108,8,54,30);
            Surface(state,active?Marigold:Paper);
            TextAt(state,active?"开":"关",0,0,54,30,17,Ink,true,TextAnchor.MiddleCenter);
            Bind(fade,game.ToggleForegroundFade);

            var light=Top(items,"光影",0,y+58,width-40,46);
            Surface(light,Biscuit);
            TextAt(light,"光影",16,0,200,46,19,Ink,true);
            string lightLabel=HarborSceneLooks.LightTreatment switch
            {
                HarborLightTreatment.Vibe => "暖光",
                HarborLightTreatment.Spec => "斜照",
                _ => "原版"
            };
            var lightValue=Top(light,"当前光影",width-142,8,88,30);
            Surface(lightValue,Marigold);
            TextAt(lightValue,lightLabel,0,0,88,30,17,Ink,true,TextAnchor.MiddleCenter);
            Bind(light,game.CycleLightTreatment);

            var nightLights=Top(items,"夜间灯光",0,y+110,width-40,46);
            Surface(nightLights,Biscuit);
            TextAt(nightLights,"夜间灯光",16,0,230,46,19,Ink,true);
            bool lit=game.NightLightsEnabled;
            var nightValue=Top(nightLights,"灯光状态",width-108,8,54,30);
            Surface(nightValue,lit?Marigold:Paper);
            TextAt(nightValue,lit?"开":"关",0,0,54,30,17,Ink,true,TextAnchor.MiddleCenter);
            Bind(nightLights,game.ToggleNightLights);
            y+=52;

            var glow = Top(items, "夜间辉光", 0, y+110, width-40, 46);
            Surface(glow, Biscuit);
            TextAt(glow, "夜间辉光", 16, 0, 230, 46, 19, Ink, true);
            bool glows = game.World.NightGlow.Mode != HarborGlowMode.Off;
            var glowState = Top(glow, "辉光状态", width-108, 8, 54, 30);
            Surface(glowState, glows ? Marigold : Paper);
            TextAt(glowState, glows ? "开" : "关", 0, 0, 54, 30, 17, Ink, true, TextAnchor.MiddleCenter);
            Bind(glow, game.ToggleNightGlow);
            y += 52;

            if (game.HasAmbientOcclusion)
            {
                var occlusion=Top(items,"环境遮蔽",0,y+110,width-40,46);
                Surface(occlusion,Biscuit);
                TextAt(occlusion,"环境遮蔽",16,0,230,46,19,Ink,true);
                bool occluded=game.AmbientOcclusionEnabled;
                var occlusionValue=Top(occlusion,"遮蔽状态",width-108,8,54,30);
                Surface(occlusionValue,occluded?Marigold:Paper);
                TextAt(occlusionValue,occluded?"开":"关",0,0,54,30,17,Ink,true,TextAnchor.MiddleCenter);
                Bind(occlusion,game.ToggleAmbientOcclusion);
                y+=52;
            }

            var lines=Top(items,"角色描边",0,y+110,width-40,46);
            Surface(lines,Biscuit);
            TextAt(lines,"角色描边",16,0,230,46,19,Ink,true);
            bool lined=game.World.CharacterLines.Mode!=CharacterLineMode.Off;
            var lineValue=Top(lines,"描边状态",width-108,8,54,30);
            Surface(lineValue,lined?Marigold:Paper);
            TextAt(lineValue,lined?"开":"关",0,0,54,30,17,Ink,true,TextAnchor.MiddleCenter);
            Bind(lines,game.ToggleCharacterLines);

            var contact=Top(items,"接地阴影",0,y+162,width-40,46);
            Surface(contact,Biscuit);
            TextAt(contact,"接地阴影",16,0,230,46,19,Ink,true);
            bool grounded=game.World.GroundContact.Mode!=GroundContactMode.Original;
            var contactValue=Top(contact,"阴影状态",width-108,8,54,30);
            Surface(contactValue,grounded?Marigold:Paper);
            TextAt(contactValue,grounded?"开":"关",0,0,54,30,17,Ink,true,TextAnchor.MiddleCenter);
            Bind(contact,game.ToggleGroundContact);
            var aa=Top(items,"抗锯齿",0,y+214,width-40,46);
            Surface(aa,Biscuit);
            TextAt(aa,"抗锯齿",16,0,230,46,19,Ink,true);
            var aaLabel=game.EdgeStability switch
            {
                EdgeStabilityMode.Vibe => "精细",
                EdgeStabilityMode.Spec => "均衡",
                _ => "关"
            };
            var aaValue=Top(aa,"抗锯齿档位",width-126,8,72,30);
            Surface(aaValue,game.EdgeStability==EdgeStabilityMode.Off?Paper:Marigold);
            TextAt(aaValue,aaLabel,0,0,72,30,17,Ink,true,TextAnchor.MiddleCenter);
            Bind(aa,game.CycleEdgeStability);
            var finish=Top(items,"角色材质",0,y+266,width-40,46);
            Surface(finish,Biscuit);
            TextAt(finish,"角色材质",16,0,230,46,19,Ink,true);
            bool polished=game.CharacterFinish!=CharacterFinishMode.Original;
            var finishValue=Top(finish,"材质状态",width-108,8,54,30);
            Surface(finishValue,polished?Marigold:Paper);
            TextAt(finishValue,polished?"开":"关",0,0,54,30,17,Ink,true,TextAnchor.MiddleCenter);
            Bind(finish,game.ToggleCharacterFinish);
            var shelter=Top(items,"檐下光照",0,y+318,width-40,46);
            Surface(shelter,Biscuit);
            TextAt(shelter,"檐下光照",16,0,230,46,19,Ink,true);
            bool sheltered=game.World.ShelterLight.Mode!=ShelterLightMode.Off;
            var shelterValue=Top(shelter,"檐下状态",width-108,8,54,30);
            Surface(shelterValue,sheltered?Marigold:Paper);
            TextAt(shelterValue,sheltered?"开":"关",0,0,54,30,17,Ink,true,TextAnchor.MiddleCenter);
            Bind(shelter,game.ToggleShelterLight);
            var workshop=Top(items,"场景材质",0,y+370,width-40,46);
            Surface(workshop,Biscuit);
            TextAt(workshop,"场景材质",16,0,230,46,19,Ink,true);
            var workshopValue=Top(workshop,"场景材质状态",width-108,8,54,30);
            Surface(workshopValue,game.WorkshopMaterials?Marigold:Paper);
            TextAt(workshopValue,game.WorkshopMaterials?"开":"关",0,0,54,30,17,Ink,true,TextAnchor.MiddleCenter);
            Bind(workshop,game.ToggleWorkshopMaterials);
            var mist=Top(items,"河岸薄雾",0,y+422,width-40,46);
            Surface(mist,Biscuit);
            TextAt(mist,"河岸薄雾",16,0,230,46,19,Ink,true);
            bool mistOn=game.World.RiverMist.Mode!=RiverMistMode.Off;
            var mistValue=Top(mist,"薄雾状态",width-108,8,54,30);
            Surface(mistValue,mistOn?Marigold:Paper);
            TextAt(mistValue,mistOn?"开":"关",0,0,54,30,17,Ink,true,TextAnchor.MiddleCenter);
            Bind(mist,game.ToggleRiverMist);
            var grass=Top(items,"草丛",0,y+474,width-40,46);
            Surface(grass,Biscuit);
            TextAt(grass,"草丛",16,0,230,46,19,Ink,true);
            bool grassOn=game.World.MeadowGrass.Mode!=MeadowGrassMode.Off;
            var grassValue=Top(grass,"草丛状态",width-108,8,54,30);
            Surface(grassValue,grassOn?Marigold:Paper);
            TextAt(grassValue,grassOn?"开":"关",0,0,54,30,17,Ink,true,TextAnchor.MiddleCenter);
            Bind(grass,game.ToggleMeadowGrass);
            var shore=Top(items,"岸景倒影",0,y+526,width-40,46);
            Surface(shore,Biscuit);
            TextAt(shore,"岸景倒影",16,0,230,46,19,Ink,true);
            bool shoreOn=game.World.ShoreReflection.Mode!=ShoreReflectionMode.Off;
            var shoreValue=Top(shore,"倒影状态",width-108,8,54,30);
            Surface(shoreValue,shoreOn?Marigold:Paper);
            TextAt(shoreValue,shoreOn?"开":"关",0,0,54,30,17,Ink,true,TextAnchor.MiddleCenter);
            Bind(shore,game.ToggleShoreReflection);
            var snow=Top(items,"冬季积雪",0,y+578,width-40,46);
            Surface(snow,Biscuit);
            TextAt(snow,"冬季积雪",16,0,230,46,19,Ink,true);
            bool snowOn=game.World.WinterSurface.Mode!=WinterSurfaceMode.Off;
            var snowValue=Top(snow,"积雪状态",width-108,8,54,30);
            Surface(snowValue,snowOn?Marigold:Paper);
            TextAt(snowValue,snowOn?"开":"关",0,0,54,30,17,Ink,true,TextAnchor.MiddleCenter);
            Bind(snow,game.ToggleWinterSurface);
            var window=Top(items,"小屋窗光",0,y+630,width-40,46);
            Surface(window,Biscuit);
            TextAt(window,"小屋窗光",16,0,230,46,19,Ink,true);
            bool windowOn=game.World.Cottage.WindowLight.Mode!=WindowLightMode.Off;
            var windowValue=Top(window,"窗光状态",width-108,8,54,30);
            Surface(windowValue,windowOn?Marigold:Paper);
            TextAt(windowValue,windowOn?"开":"关",0,0,54,30,17,Ink,true,TextAnchor.MiddleCenter);
            Bind(window,game.ToggleWindowLight);
            FinishSheet(sheet,viewport,items,width,y+676);
        }
        void KitchenSheet()
        {
            const float width = 546;
            var farm = game.State;
            var sheet = BeginSheet(ScreenPanel.Kitchen, "河岸灶台", "kitchen", width);
            var items = List(sheet, width, out var viewport);
            float y = 0;
            foreach (var recipe in farm.recipes)
            {
                if (!farm.RecipeUnlocked(recipe)) continue;
                float height = 66 + 33 * recipe.ingredients.Length;
                var entry = Top(items, recipe.name, 0, y, width - 40, height);
                Surface(entry, Biscuit);
                Icon(entry, recipe.id, 9, 6, 54, "kitchen");
                TextAt(entry, recipe.name, 72, 6, 207, 31, 22, Ink, true);
                TextAt(entry, $"成品 {farm.DishCount(recipe.id)}  ·  售 {recipe.sell} 枚", 72, 36, 208, 25, 16, Subtle);
                int servings = farm.MaxCookable(recipe, out string reason);
                bool batch = servings >= 2;
                var order = farm.TrackedOrder;
                bool forOrder = order!=null && Array.Exists(order.needs,
                    line => line.id==recipe.id && farm.MissingForOrderLine(line)>0);
                string cookLabel= !forOrder ? "做一份" : farm.TrackedOrderDay==farm.day ? "做委托菜" : "为明日备菜";
                Button(entry, "烹饪" + recipe.name, servings > 0 ? cookLabel : reason,
                    batch ? width-250 : width-206, 15, batch ? 91 : 153, 42,
                    () => game.Cook(recipe), servings > 0, true);
                if (servings == 2)
                    Button(entry, "批量烹饪" + recipe.name, "做 2 份",
                        width-153, 15, 100, 42, () => game.Cook(recipe, 2), fill: Paper);
                else if (servings > 2)
                    Button(entry, "批量烹饪" + recipe.name, "选份数",
                        width-153, 15, 100, 42, () => ChooseCookingQuantity(sheet, recipe), fill: Paper);
                float offset = 61;
                foreach (var ingredient in recipe.ingredients)
                {
                    int inBag = farm.Item(ingredient.cropId).produce;
                    Icon(entry, ingredient.cropId, 18, offset, 30);
                    TextAt(entry, farm.ProductDefinition(ingredient.cropId).name, 57, offset, 150, 30, 17, Ink);
                    TextAt(entry, $"需要 {ingredient.count}　篮中 {inBag}", 212, offset, width - 267, 30,
                        17, inBag < ingredient.count ? Clay : Subtle, false, TextAnchor.MiddleRight);
                    offset += 33;
                }
                y += height + 8;
            }
            FinishSheet(sheet, viewport, items, width, Mathf.Max(0, y - 8));
            if (toastPanel.gameObject.activeSelf) toastPanel.SetAsLastSibling();
        }

        internal bool DismissQuantity()
        {
            if (!quantityCard) return false;
            quantityCard.gameObject.SetActive(false);
            UnityEngine.Object.Destroy(quantityCard.gameObject);
            quantityCard = null;
            sheetBehindQuantity.gameObject.SetActive(true);
            sheetBehindQuantity = null;
            return true;
        }

        void ChooseCookingQuantity(RectTransform kitchen, Recipe recipe)
        {
            int capacity = game.State.MaxCookable(recipe);
            if (capacity < 3)
            {
                Open(ScreenPanel.Kitchen);
                return;
            }
            const float width = 404, inner = width - 40;
            BeginQuantitySheet(kitchen,"烹饪份数",width);
            Icon(quantityCard, recipe.id, 20, 14, 50, "kitchen");
            TextAt(quantityCard, recipe.name, 82, 15, width-102, 48, 25, Ink, true);
            var items = List(quantityCard, width, out var viewport, 76);
            int selected = 2;
            var ingredientLabels = new Text[recipe.ingredients.Length];
            float top = 55;
            var use = Top(items, "用料", 0, top, inner, 37 + recipe.ingredients.Length * 35);
            Surface(use, Biscuit);
            TextAt(use, "本次用料", 12, 4, inner-24, 29, 16, Subtle, true);
            for (int i=0; i<recipe.ingredients.Length; i++)
            {
                var ingredient = recipe.ingredients[i];
                float row = 33 + i*35;
                Icon(use, ingredient.cropId, 12, row+1, 28);
                TextAt(use, game.State.ProductDefinition(ingredient.cropId).name, 47, row, inner-148, 30, 18, Ink);
                ingredientLabels[i] = TextAt(use, "", inner-100, row, 86, 30, 18, Clay, true, TextAnchor.MiddleRight);
                ingredientLabels[i].name = "本次用料-" + ingredient.cropId;
            }
            top += use.sizeDelta.y + 14;
            Button(items, "取消选择份数", "取消", 0, top, 108, 42, () => DismissQuantity());
            var submit = Button(items, "确认烹饪份数", "", 116, top, inner-116, 42,
                () => game.Cook(recipe, selected), true, true);
            var submitLabel=submit.GetComponentInChildren<Text>();
            QuantityStepper(items,"制作份数","份","所选烹饪份数","选择最多份",capacity,0,count=>
            {
                selected=count;
                submitLabel.text=$"做 {count} 份";
                for(int i=0;i<ingredientLabels.Length;i++)
                    ingredientLabels[i].text=$"× {recipe.ingredients[i].count*count}";
            });
            FinishSheet(quantityCard, viewport, items, width, top+42);
        }

        float DishRow(RectTransform items, Recipe recipe, float width, float y, bool market)
        {
            var farm = game.State;
            var row = Top(items, recipe.name, 0, y, width, 62);
            Surface(row, Biscuit);
            Icon(row, recipe.id, 7, 5, 50, "kitchen");
            TextAt(row, recipe.name, 67, 3, width - 228, 31, 19, Ink, true);
            TextAt(row, $"篮中 {farm.DishCount(recipe.id)} 份", 67, 32, width - 220, 24, 16, Subtle);
            if (market)
                Button(row, "出售" + recipe.name, $"卖一份  +{recipe.sell}", width - 149, 10, 137, 42,
                    () => game.SellDish(recipe), farm.CanSellDish(recipe), true);
            return y + 68;
        }

    }
}
