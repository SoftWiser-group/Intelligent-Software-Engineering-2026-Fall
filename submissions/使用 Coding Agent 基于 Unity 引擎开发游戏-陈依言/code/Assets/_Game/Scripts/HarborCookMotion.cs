using UnityEngine;

namespace SproutHarbor
{
    internal sealed class HarborCookMotion
    {
        internal const float PlateAt = 1.18f;
        internal const float LadleLength = .835f;
        readonly Transform stove, ladle;
        readonly Vector3 parkedPosition;
        readonly Quaternion parkedRotation;

        internal Vector3 Pot => stove.TransformPoint(new Vector3(.454f, 1.019f, .032f));
        internal Vector3 Scoop => ladle.TransformPoint(Vector3.forward * LadleLength);
        internal Vector3 Grip => ladle.position;
        internal Vector3 Target { get; private set; }
        internal bool Held { get; private set; }

        internal HarborCookMotion(HarborWorld world, Transform stove)
        {
            this.stove = stove;
            ladle = world.Model("KitchenLadle", Vector3.zero, parent: stove);
            parkedPosition = stove.TransformPoint(new Vector3(.51f, 1.215f, -.64f));
            parkedRotation = stove.rotation * Quaternion.LookRotation(new Vector3(-.055f, -.143f, .820f));
            Park();
        }

        internal bool WithinReach(Vector3 player)
        {
            var offset = Vector3.ProjectOnPlane(Pot - player, Vector3.up);
            return offset.sqrMagnitude < 1.26f * 1.26f;
        }

        internal void Park()
        {
            ladle.SetPositionAndRotation(parkedPosition, parkedRotation);
            Held = false;
        }

        internal void Tick(float seconds, Transform stand, Transform serving, FarmerRig rig, float dt)
        {
            float reach = Ease(seconds, 0f, .23f);
            float stir = Ease(seconds, .23f, .79f);
            float serve = Ease(seconds, .77f, PlateAt);
            float lift = Mathf.Sin(serve * Mathf.PI);
            // The bowl extends below its pivot, so it can dip into the broth while the shaft clears the lip.
            var circle = new Vector3(Mathf.Sin(stir * 2 * Mathf.PI) * .059f, .032f,
                -Mathf.Cos(stir * 2 * Mathf.PI) * .054f);
            var pan = Pot + stove.TransformVector(circle);
            var bowl = serving.position + Vector3.up * .17f;
            Target = Vector3.Lerp(pan, bowl, serve) + Vector3.up * (.20f * lift + .16f * (1 - reach));

            var face = Vector3.ProjectOnPlane(Vector3.Lerp(Pot, bowl, serve * .85f) - stand.position, Vector3.up);
            if (face.sqrMagnitude > .04f)
                stand.rotation = Quaternion.RotateTowards(stand.rotation, Quaternion.LookRotation(face), dt * 660f);

            var hand = rig.CookGrip(Target, reach);
            var pointing = Quaternion.LookRotation(Target - hand, Vector3.up);
            ladle.SetPositionAndRotation(Vector3.Lerp(parkedPosition, hand, reach),
                Quaternion.Slerp(parkedRotation, pointing, reach));
            Held = reach >= .99f;
        }

        static float Ease(float seconds, float start, float end) =>
            Mathf.SmoothStep(0, 1, Mathf.InverseLerp(start, end, seconds));
    }
}
