namespace SproutHarbor
{
    internal readonly struct HenFootPose
    {
        internal readonly float Forward, Lift, Pitch;

        internal HenFootPose(float forward, float lift, float pitch)
        {
            Forward = forward;
            Lift = lift;
            Pitch = pitch;
        }
    }
}
