using System;
using System.Linq;
using UnityEngine;

namespace SproutHarbor
{
    internal static class OrderPreparationStudy
    {
        // This fixture shares one ingredient between the fresh and cooked lines.
        // Evaluate both predictions before using the real kitchen to find the outcome.
        internal static void Check(Crop[] crops)
        {
            var fresh = new OrderLine { id = "mandarin", count = 2 };
            var jam = new OrderLine { id = "mandarin_jam", count = 1 };
            var order = new MarketOrder { needs = new[] { fresh, jam } };
            int cases = 0, independentWrong = 0, planWrong = 0;
            for (int jars = 0; jars <= 1; jars++)
            {
                for (int fruit = 0; fruit <= 5; fruit++)
                {
                    var farm = new FarmState();
                    farm.Bind(crops);
                    farm.Item(fresh.id).produce = fruit;
                    farm.dishes.Single(d => d.id == jam.id).count = jars;
                    var recipe = farm.FindRecipe(jam.id);

                    bool hasFresh = farm.MissingForOrderLine(fresh) == 0;
                    bool hasJam = farm.MissingForOrderLine(jam) == 0;
                    bool independent = hasFresh && (hasJam || farm.CanCook(recipe, out _));
                    var gaps = farm.OrderIngredientGaps(order);
                    bool planned = hasFresh && gaps.Count == 0;

                    if (fruit == 3 && jars == 0 &&
                        (gaps.Count != 1 || gaps[0].crop.id != fresh.id || gaps[0].missing != 1))
                        throw new InvalidOperationException("Expected one more orange after allowing for fresh delivery.");
                    if (!hasJam) farm.Cook(recipe, out _);
                    bool readyAfterCooking = order.needs.All(line => farm.MissingForOrderLine(line) == 0);
                    if (independent != readyAfterCooking) independentWrong++;
                    if (planned != readyAfterCooking) planWrong++;
                    cases++;
                }
            }

            if (independentWrong != 2 || planWrong != 0)
                throw new InvalidOperationException($"Order preparation study: independent={independentWrong}, planned={planWrong}");
            Debug.Log($"SPROUT_ORDER_PLAN cases={cases} independentWrong={independentWrong} planWrong={planWrong}");
        }

        internal static void CheckDueDate(Crop[] crops)
        {
            const int due=29;
            const string breakfast="breakfast";
            var farm=new FarmState {day=28,deliveryDay=26,coins=4};
            farm.Bind(crops);
            FarmState Reload(FarmState state)
            {
                var restored=JsonUtility.FromJson<FarmState>(JsonUtility.ToJson(state));
                restored.Bind(crops);
                return restored;
            }
            void Need(bool condition,string failure)
            {
                if(!condition)throw new InvalidOperationException(failure);
            }

            Need(farm.TomorrowOrder?.id==breakfast && farm.SetOrderTracked(due,breakfast,true),
                "Could not record a valid future order.");
            Need(!farm.SetOrderTracked(due,"picnic",true) && !farm.SetOrderTracked(due+4,breakfast,true),
                "An outdated order reference replaced the note.");
            farm=Reload(farm);
            Need(farm.IsTrackingOrderOn(due) && farm.TrackedOrder?.id==breakfast,
                "A future note did not survive saving.");
            var missed=Reload(farm);

            farm.Item("radish").produce=2;
            farm.dishes.Single(d=>d.id=="mandarin_jam").count=1;
            Need(!farm.FillOrder() && farm.coins==4,"Tomorrow's stock could be sold a day early.");
            farm.Item("pumpkin").produce=1;
            farm.dishes.Single(d=>d.id=="radish_soup").count=1;
            Need(farm.FillOrder() && farm.coins==37 && farm.IsTrackingOrderOn(due)
                && farm.DishCount("mandarin_jam")==1 && farm.Item("radish").produce==2,
                "Today's sale consumed tomorrow's plan or stock.");
            farm.Sleep();
            farm=Reload(farm);
            Need(farm.IsTrackingOrderOn(farm.day) && farm.FillOrder() && farm.coins==65
                && farm.DishCount("mandarin_jam")==0 && farm.Item("radish").produce==0
                && !farm.IsOrderTracked && !farm.FillOrder(),
                "The promoted order could not be settled exactly once.");

            // An ID-only note would show the same breakfast on a later rotation.
            int idOnlyRevived=0, scheduledRevived=0;
            while(missed.day<due+4)
            {
                missed.Sleep();
                missed=Reload(missed);
                if(missed.day<=due)continue;
                if(missed.TodayOrder?.id==breakfast)idOnlyRevived++;
                if(missed.IsOrderTracked)scheduledRevived++;
            }
            Need(idOnlyRevived==1 && scheduledRevived==0,"The missed note resurfaced on a later rotation.");
            Debug.Log($"SPROUT_ORDER_SCHEDULE idOnlyRevived={idOnlyRevived} scheduledRevived={scheduledRevived} reload=true earlyPaid=false payouts=33,28");
        }
    }
}
