using System;
using System.Collections;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        const float GaitDt = 1f / 60f;
        const int GaitFrames = 102, GaitWarmup = 18;
        static readonly Vector3 GaitLane = new(-4.5f, 0, -2.92f);

        struct GaitFrame
        {
            public Vector3 root, left, right;
            public bool leftDown, rightDown;
        }

        GaitFrame ReadGait() => new()
        {
            root = game.Player.position,
            left = game.StudySole(true),
            right = game.StudySole(false),
            leftDown = game.StudyStance(true),
            rightDown = game.StudyStance(false)
        };

        static float GaitXZ(Vector3 a, Vector3 b) =>
            new Vector2(a.x - b.x, a.z - b.z).magnitude;

        GaitFrame GaitStep(Vector3 direction, bool run = false)
        {
            var eye = game.World.View.transform;
            var forward = Vector3.ProjectOnPlane(eye.forward, Vector3.up).normalized;
            var right = Vector3.ProjectOnPlane(eye.right, Vector3.up).normalized;
            game.Step(new Vector2(Vector3.Dot(direction, right), Vector3.Dot(direction, forward)), run, GaitDt);
            game.TickStudyGait(GaitDt);
            return ReadGait();
        }

        GaitFrame StartGaitRun(bool legacy, Vector3 start, Vector3 heading)
        {
            game.Player.rotation = Quaternion.LookRotation(heading);
            game.Warp(start);
            Physics.SyncTransforms();
            game.SetStudyGait(legacy);
            for (int i = 0; i < 18; i++) GaitStep(Vector3.zero);
            return ReadGait();
        }

        GaitFrame[] LaneGait(bool legacy, bool run)
        {
            var trace = new GaitFrame[GaitFrames + 1];
            trace[0] = StartGaitRun(legacy, GaitLane, Vector3.right);
            for (int i = 1; i < trace.Length; i++) trace[i] = GaitStep(Vector3.right, run);
            return trace;
        }

        struct GaitSlip
        {
            public float oldDistance, newDistance, duration;
            public int contacts;
        }

        static GaitSlip MeasureFoot(GaitFrame[] contact, GaitFrame[] legacy, bool left)
        {
            var slip = new GaitSlip();
            for (int i = GaitWarmup + 1; i < contact.Length; i++)
            {
                bool before = left ? contact[i-1].leftDown : contact[i-1].rightDown;
                bool now = left ? contact[i].leftDown : contact[i].rightDown;
                if (!before && now) slip.contacts++;
                if (!before || !now) continue;
                Vector3 Sole(GaitFrame frame) => left ? frame.left : frame.right;
                slip.oldDistance += GaitXZ(Sole(legacy[i]), Sole(legacy[i-1]));
                slip.newDistance += GaitXZ(Sole(contact[i]), Sole(contact[i-1]));
                slip.duration += GaitDt;
            }
            return slip;
        }

        int CheckLaneGait(bool run)
        {
            var contact = LaneGait(false, run);
            var legacy = LaneGait(true, run);
            float rootError = 0, highLift = 0;
            int photoFrame = GaitWarmup;
            for (int i = 0; i < contact.Length; i++)
            {
                rootError = Mathf.Max(rootError, Vector3.Distance(contact[i].root, legacy[i].root));
                float lift = Mathf.Abs(contact[i].left.y - contact[i].right.y);
                if (i > GaitWarmup && lift > highLift) { highLift = lift; photoFrame = i; }
            }
            var left = MeasureFoot(contact, legacy, true);
            var right = MeasureFoot(contact, legacy, false);
            float duration = left.duration + right.duration;
            float oldSpeed = (left.oldDistance + right.oldDistance) / Mathf.Max(.001f, duration);
            float newSpeed = (left.newDistance + right.newDistance) / Mathf.Max(.001f, duration);
            float distance = contact[^1].root.x - contact[0].root.x;
            string mode = run ? "run" : "walk";
            Debug.Log(FormattableString.Invariant($"SPROUT_GAIT_LANE mode={mode} hz=60 motionSeconds={GaitFrames*GaitDt:F2} rootM={distance:F3} matchedErrorM={rootError:F5} stanceFootSeconds={duration:F3} leftContacts={left.contacts} rightContacts={right.contacts} legacySlipMps={oldSpeed:F3} contactSlipMps={newSpeed:F3} peakSwingSeparationM={highLift:F3}"));
            Need(rootError < .003f && distance > (run ? 7.7f : 4.8f), mode+" gait changed the real motor trajectory");
            Need(left.contacts >= 2 && right.contacts >= 2 && left.duration > .30f && right.duration > .30f,
                mode+" did not sample sustained stance on both boots");
            Need(newSpeed < oldSpeed * .15f && highLift > .038f, mode+" feet did not plant and clear the ground");
            return photoFrame;
        }

        float PushWall(bool legacy, out float stoppedZ, out float rootDrift)
        {
            var start = StartGaitRun(legacy, new Vector3(-5f,0,.72f), Vector3.forward);
            // The cottage's actual front collider begins at z=1.90. Let the motor contact
            // it and a previous swing settle while still holding forward.
            for (int i=0; i<65; i++) GaitStep(Vector3.forward);
            var first = ReadGait();
            var previous = first;
            float footTravel = 0;
            rootDrift = 0;
            const int count = 36;
            for (int i=0; i<count; i++)
            {
                var frame = GaitStep(Vector3.forward);
                rootDrift = Mathf.Max(rootDrift, GaitXZ(first.root,frame.root));
                footTravel += GaitXZ(previous.left,frame.left) + GaitXZ(previous.right,frame.right);
                previous = frame;
            }
            stoppedZ = first.root.z;
            Need(stoppedZ > start.root.z + .58f && stoppedZ < 1.82f && rootDrift < .009f,
                "wall sample did not reach and hold the actual cottage collider");
            return footTravel / (2 * count * GaitDt);
        }

        void CheckGaitWall()
        {
            float legacy = PushWall(true, out float oldZ, out float oldDrift);
            float contact = PushWall(false, out float newZ, out float newDrift);
            Debug.Log(FormattableString.Invariant($"SPROUT_GAIT_WALL seconds={36*GaitDt:F2} stopZ={newZ:F3} matchedZM={Mathf.Abs(oldZ-newZ):F5} rootDriftM={Mathf.Max(oldDrift,newDrift):F5} oldFootMps={legacy:F3} newFootMps={contact:F3}"));
            Need(Mathf.Abs(oldZ-newZ) < .004f && legacy > .10f && contact < .08f,
                "blocked movement did not leave the new boots stationary");
        }

        void CheckGaitTransitions()
        {
            var neutral = StartGaitRun(false, GaitLane, Vector3.right);
            for (int i=0; i<34; i++) GaitStep(Vector3.right);
            var released = ReadGait();
            int lastOutside = 0;
            for (int i=1; i<=36; i++)
            {
                var frame = GaitStep(Vector3.zero);
                Need(GaitXZ(frame.root,released.root)<.006f, "released input continued to move the motor");
                // The CharacterController may settle at a different root height on the same
                // flat lane. Measure the horizontal pose around the root and the actual floor height.
                var left = frame.left - new Vector3(frame.root.x,0,frame.root.z);
                var right = frame.right - new Vector3(frame.root.x,0,frame.root.z);
                var rest = new Vector3(neutral.root.x,0,neutral.root.z);
                if (Vector3.Distance(left,neutral.left-rest) > .035f ||
                    Vector3.Distance(right,neutral.right-rest) > .035f) lastOutside = i;
            }
            float settled = (lastOutside+1)*GaitDt;
            var standing=ReadGait();
            Need(settled <= .35f,
                $"boots failed to return after {settled:F3}s. Rest offsets L={neutral.left-neutral.root:F4} R={neutral.right-neutral.root:F4}, final L={standing.left-standing.root:F4} R={standing.right-standing.root:F4}, positions {neutral.root:F4} to {standing.root:F4}, facing {game.Player.forward:F4}");

            for (int i=0; i<32; i++) GaitStep(Vector3.right);
            var turn = ReadGait();
            var previous = turn;
            float largestJump = 0;
            int jumpFrame=0;
            for (int i=0; i<22; i++)
            {
                var frame = GaitStep(Vector3.left);
                float jump=Mathf.Max(Vector3.Distance(frame.left,previous.left),Vector3.Distance(frame.right,previous.right));
                if(jump>largestJump){largestJump=jump;jumpFrame=i+1;}
                previous = frame;
            }
            float reversed = turn.root.x - previous.root.x;
            Debug.Log(FormattableString.Invariant($"SPROUT_GAIT_TRANSITIONS stopSeconds={settled:F3} reverseFrames=22 reverseM={reversed:F3} maxBootDeltaM={largestJump:F3} maxAt={jumpFrame}"));
            Need(reversed > .98f && Vector3.Dot(game.Player.forward,Vector3.left)>.98f && largestJump<.17f,
                "immediate reversal lost the motor direction or teleported a boot");
        }

        IEnumerator GaitPortrait(bool legacy, int frameNumber)
        {
            string name = legacy ? "70-GaitLegacy" : "71-GaitContact";
            if (!CaptureRequested(name)) yield break;
            StartGaitRun(legacy, GaitLane, Vector3.right);
            for (int i=0; i<frameNumber; i++) GaitStep(Vector3.right, true);
            var eye = game.World.View;
            game.World.Frame(game.Player.position,true);
            // View from the cleared field side. The south bank's foreground crown covers
            // the boots when viewed from the other side of this same lane.
            var offset = new Vector3(.33f,.50f,1).normalized;
            eye.transform.SetPositionAndRotation(game.Player.position + Vector3.up*.78f + offset*8,
                Quaternion.LookRotation(-offset));
            eye.orthographicSize=1.29f;
            yield return Picture(name);
        }

        IEnumerator CheckFarmerGait()
        {
            var eye=game.World.View;
            var canvas=GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            var actorPosition=game.Player.position;
            var actorYaw=game.Player.rotation;
            var cameraPosition=eye.transform.position;
            var cameraRotation=eye.transform.rotation;
            float zoom=eye.orthographicSize, timeScale=Time.timeScale;
            bool enabledBefore=game.enabled, hudBefore=canvas.enabled;
            Need(!game.Working && !game.PlacingSprinkler && !game.ChargingWater && game.Hud.Panel==ScreenPanel.None,
                "gait study requires an idle farmer in the world");
            try
            {
                game.enabled=false;
                Time.timeScale=0;
                CheckLaneGait(false);
                int swing=CheckLaneGait(true);
                CheckGaitWall();
                CheckGaitTransitions();
                canvas.enabled=false;
                yield return GaitPortrait(true,swing);
                yield return GaitPortrait(false,swing);
            }
            finally
            {
                game.Player.rotation=actorYaw;
                game.Warp(actorPosition);
                game.SetStudyGait(false);
                game.TickStudyGait(0);
                eye.transform.SetPositionAndRotation(cameraPosition,cameraRotation);
                eye.orthographicSize=zoom;
                canvas.enabled=hudBefore;
                Time.timeScale=timeScale;
                game.enabled=enabledBefore;
            }
        }
    }
}
