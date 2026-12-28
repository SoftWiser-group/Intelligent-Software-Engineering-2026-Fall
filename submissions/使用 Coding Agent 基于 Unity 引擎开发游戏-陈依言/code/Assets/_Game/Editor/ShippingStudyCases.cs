using System;
using System.Collections.Generic;
using System.Reflection;

namespace SproutHarbor.Study
{
    public sealed class ShippingFixture
    {
        readonly Type type;
        readonly Func<object, Type, object> reload;
        object box;

        public ShippingFixture(Type type, Func<object, Type, object> reload)
        {
            this.type = type;
            this.reload = reload;
            box = Activator.CreateInstance(type);
        }

        object Call(string method, object[] args)
        {
            return type.GetMethod(method, BindingFlags.Instance | BindingFlags.Public).Invoke(box, args);
        }

        public bool Put(string crop, int price, ref int stock)
        {
            object[] args = {crop, price, stock};
            bool ok = (bool)Call("Deposit", args);
            stock = (int)args[2];
            return ok;
        }

        public bool Take(string crop, ref int stock)
        {
            object[] args = {crop, stock};
            bool ok = (bool)Call("Withdraw", args);
            stock = (int)args[1];
            return ok;
        }

        public int Pay(int day, ref int coins)
        {
            object[] args = {day, coins};
            int paid = (int)Call("Settle", args);
            coins = (int)args[1];
            return paid;
        }

        public void Restore() { box = reload(box, type); }
        public int Count(string crop) { return (int)Call("Count", new object[] {crop}); }
        public int Value { get { return (int)type.GetProperty("Value").GetValue(box, null); } }
    }

    [Serializable] public sealed class ShippingObservation
    {
        public string group, id, failure;
        public bool passed;
    }

    public static class ShippingStudyCases
    {
        static void Expect(bool condition, string expectation)
        {
            if (!condition) throw new InvalidOperationException(expectation);
        }

        // Each scenario gets its own empty container. Both arms see exactly these checks.
        public static List<ShippingObservation> Run(Type type, Func<object, Type, object> reload)
        {
            var results = new List<ShippingObservation>();
            Action<string, string, Action<ShippingFixture>> check = (group, id, scenario) =>
            {
                var result = new ShippingObservation {group=group, id=id};
                try
                {
                    scenario(new ShippingFixture(type, reload));
                    result.passed = true;
                }
                catch (Exception e) { result.failure = e.GetBaseException().Message; }
                results.Add(result);
            };

            check("shared", "deposit_one", b => {
                int n=2; Expect(b.Put("radish",4,ref n) && n==1 && b.Count("radish")==1 && b.Value==4,"one item moves from stock to the box");
            });
            check("shared", "withdraw_before_sleep", b => {
                int n=1; b.Put("radish",4,ref n); Expect(b.Take("radish",ref n) && n==1 && b.Value==0 && b.Count("radish")==0,"take back the item and its price");
            });
            check("shared", "no_stock_no_deposit", b => {
                int n=0; Expect(!b.Put("radish",4,ref n) && n==0 && b.Value==0,"empty inventory stays empty");
            });
            check("shared", "missing_crop", b => {
                int n=1; b.Put("radish",4,ref n); Expect(!b.Take("pumpkin",ref n) && n==0 && b.Value==4,"wrong crop leaves inventory and box intact");
            });
            check("shared", "full_inventory", b => {
                int n=1; b.Put("radish",4,ref n); n=99; Expect(!b.Take("radish",ref n) && n==99 && b.Value==4,"withdrawal respects stack cap");
                n=98; Expect(b.Take("radish",ref n) && n==99 && b.Value==0,"last open slot accepts item");
            });
            check("shared", "next_morning_payout", b => {
                int n=2,coins=7; b.Put("radish",4,ref n); b.Put("pumpkin",15,ref n);
                Expect(n==0 && b.Pay(2,ref coins)==19 && coins==26 && b.Value==0,"next morning pays total and clears box");
            });
            check("shared", "pre_sleep_reload", b => {
                int n=2,coins=1; b.Put("radish",4,ref n); b.Put("pumpkin",15,ref n); b.Restore();
                Expect(b.Count("radish")==1 && b.Count("pumpkin")==1 && b.Pay(2,ref coins)==19 && coins==20,"pending goods survive reload");
            });
            check("shared", "post_sleep_reload", b => {
                int n=2,coins=0; b.Put("radish",4,ref n); b.Pay(2,ref coins); b.Restore();
                Expect(b.Pay(2,ref coins)==0 && coins==4 && b.Value==0,"reloaded morning does not pay twice");
                b.Put("pumpkin",15,ref n); b.Restore();
                Expect(b.Pay(2,ref coins)==0 && b.Value==15 && b.Pay(3,ref coins)==15 && coins==19,"new goods wait for next morning");
            });

            check("contract", "mixed_price_reverse", b => {
                int n=3; b.Put("radish",4,ref n); b.Put("pumpkin",15,ref n); b.Put("radish",8,ref n);
                Expect(b.Value==27 && b.Count("radish")==2,"capture each unit price");
                b.Restore(); Expect(b.Take("radish",ref n) && n==1 && b.Value==19 && b.Count("radish")==1,"withdraw last matching unit at its own price");
            });
            check("contract", "empty_morning", b => {
                int n=1,coins=0; b.Pay(3,ref coins); b.Put("radish",4,ref n); b.Restore();
                Expect(b.Pay(3,ref coins)==0 && b.Pay(2,ref coins)==0 && b.Value==4 && b.Pay(4,ref coins)==4,"empty morning records its day");
            });
            check("contract", "invalid_crop_and_stock", b => {
                int n=1; Expect(!b.Put(" ",4,ref n) && !b.Put(null,4,ref n) && n==1 && b.Count(null)==0,"invalid identifier is rejected");
                n=100; Expect(!b.Put("radish",4,ref n) && n==100 && b.Value==0,"out-of-range inventory is rejected");
            });
            check("contract", "box_capacity_overflow", b => {
                int n=2; Expect(b.Put("radish",int.MaxValue,ref n),"max int valid");
                Expect(!b.Put("pumpkin",1,ref n) && n==1 && b.Value==int.MaxValue,"reject total above max int before changing stock");
            });
            check("contract", "wallet_overflow_retry", b => {
                int n=1,coins=int.MaxValue; b.Put("radish",4,ref n);
                Expect(b.Pay(2,ref coins)==0 && coins==int.MaxValue && b.Value==4,"overflow preserves wallet and goods");
                coins=0; Expect(b.Pay(2,ref coins)==4 && coins==4,"retry at the same day after fixing overflow");
            });
            check("contract", "invalid_day", b => {
                int n=1,coins=0; b.Put("radish",4,ref n);
                Expect(b.Pay(0,ref coins)==0 && b.Value==4 && b.Pay(1,ref coins)==4 && coins==4,"first legitimate day is one");
            });
            check("contract", "negative_price", b => {
                int n=1; Expect(!b.Put("radish",-1,ref n) && n==1 && b.Value==0,"negative price does not move item");
            });
            check("spec-extra", "zero_price", b => {
                int n=1; Expect(!b.Put("radish",0,ref n) && n==1 && b.Count("radish")==0,"non-positive price does not move item");
            });
            check("spec-extra", "negative_wallet_retry", b => {
                int n=1,coins=-1; b.Put("radish",4,ref n);
                Expect(b.Pay(2,ref coins)==0 && coins==-1 && b.Value==4,"abnormal wallet preserves day and pending goods");
                coins=0; Expect(b.Pay(2,ref coins)==4 && coins==4,"same day can retry after wallet repair");
            });
            return results;
        }
    }
}
