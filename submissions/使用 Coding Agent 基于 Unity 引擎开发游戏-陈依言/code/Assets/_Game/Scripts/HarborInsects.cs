using System;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    internal sealed class InsectActor
    {
        const float AlarmDuration = 1.32f;
        const float StartleDistance = .97f;
        readonly Transform left, right, lantern;
        readonly Quaternion leftRest, rightRest;
        Vector3 retreat;
        float alarm;
        float releasedAt = -1f;

        internal InsectSite Site { get; }
        internal Transform Body { get; }
        internal Vector3 Position => Body.position;
        internal bool Active => Body.gameObject.activeSelf;
        internal bool Alarmed => alarm > 0f;

        internal InsectActor(HarborWorld world, InsectSite site)
        {
            Site = site;
            Body = world.Model(site.Species.model, site.position);
            Body.name = "Insect " + site.id;
            string prefix = site.Species.model + "_";
            string leftName = prefix + "WingLeft";
            string rightName = prefix + "WingRight";
            string glowName = prefix + "InsectGlow";
            foreach (var node in Body.GetComponentsInChildren<Transform>(true))
            {
                if (node.name == leftName) left = node;
                if (node.name == rightName) right = node;
                if (node.name == glowName) lantern = node;
            }
            if (!left || !right || site.Species.luminous != (lantern != null))
                throw new InvalidOperationException("Incomplete insect model " + site.Species.model);
            leftRest = left.localRotation;
            rightRest = right.localRotation;
            // Tiny wingbeat silhouettes would alias in the farm's shadow atlas.
            foreach (var mesh in Body.GetComponentsInChildren<MeshRenderer>(true))
                mesh.shadowCastingMode = ShadowCastingMode.Off;
            if (lantern) world.NightGlow.Register(Body);
            Body.gameObject.SetActive(false);
        }

        internal void Reset()
        {
            alarm = 0f;
            releasedAt = -1f;
        }

        internal void Startle(Vector3 player)
        {
            if (Alarmed) return;
            retreat = Vector3.ProjectOnPlane(Position - player, Vector3.up).normalized;
            if (retreat.sqrMagnitude < .01f) retreat = Vector3.forward;
            alarm = AlarmDuration;
        }

        internal void Release(float time, Vector3 player)
        {
            Startle(player);
            releasedAt = time;
        }

        internal void Tick(FarmState farm, int season, bool rain, int minute, Vector3 player, bool sprint, bool indoors,
            bool useVibe, float time, float delta)
        {
            var species = Site.Species;
            bool released = releasedAt >= 0f && time - releasedAt < .53f;
            bool visible = !indoors && species.MeetsConditions(season, rain, minute) &&
                (!farm.VisitedInsect(Site) || released);
            bool appeared = visible && !Active;
            if (visible != Active) Body.gameObject.SetActive(visible);
            if (!visible) return;

            if (sprint && !Alarmed && !released &&
                Vector3.ProjectOnPlane(player - Position, Vector3.up).sqrMagnitude < 1.65f * 1.65f)
                Startle(player);

            Vector3 offset = useVibe
                ? InsectFlightVibe.Offset(time, Site.phase, species.radius, species.lift)
                : InsectFlightSpec.Offset(time, Site.phase, species.radius, species.lift);
            alarm = Mathf.Max(0f, alarm - delta);
            float startled = Mathf.Sin(Mathf.PI * alarm / AlarmDuration);
            Vector3 next = Site.position + offset + retreat * (StartleDistance * startled) + Vector3.up * (.32f * startled);
            Vector3 heading = Vector3.ProjectOnPlane(next - Position, Vector3.up);
            if (!appeared && delta > 0f && heading.sqrMagnitude > .000006f)
                Body.rotation = Quaternion.RotateTowards(Body.rotation, Quaternion.LookRotation(heading), 335f * delta);
            if (appeared) Body.rotation = Quaternion.Euler(0, Site.phase * Mathf.Rad2Deg, 0);
            Body.position = next;

            float speed = appeared || delta <= 0f ? 0f : heading.magnitude / delta;
            float drive = Mathf.Lerp(.32f, 1f, Mathf.Clamp01(speed / .35f));
            float flap = Mathf.Sin((time * species.wingRate + Site.phase) * Mathf.PI * 2f) * species.wingDegrees * drive;
            left.localRotation = leftRest * Quaternion.AngleAxis(-flap, Vector3.forward);
            right.localRotation = rightRest * Quaternion.AngleAxis(flap, Vector3.forward);
            if (lantern)
            {
                float pulse = .92f + .13f * Mathf.Sin(time * 3.4f + Site.phase);
                lantern.localScale = Vector3.one * pulse;
            }
        }
    }

    internal sealed class HarborInsects
    {
        internal const float Reach = 1.31f;
        readonly InsectActor[] actors;
        bool useVibe;
        float time;

        internal HarborInsects(HarborWorld world)
        {
            var sites = InsectCatalog.Current.Sites;
            actors = new InsectActor[sites.Count];
            for (int i = 0; i < sites.Count; i++) actors[i] = new InsectActor(world, sites[i]);
        }

        internal void Select(bool vibe) => useVibe = vibe;

        internal void Reset()
        {
            foreach (var actor in actors) actor.Reset();
        }

        internal void Tick(FarmState farm, Vector3 player, bool sprinting, bool indoors, float delta)
        {
            time += delta;
            int season = FarmCalendar.On(farm.day).Index;
            int minute = (FarmClock.Dawn + (int)farm.minutesSinceDawn) % 1440;
            bool rain = farm.IsRainy;
            foreach (var actor in actors)
                actor.Tick(farm, season, rain, minute, player, sprinting, indoors, useVibe, time, delta);
        }

        internal InsectActor Aim(FarmState farm, Vector3 player, Vector3 forward)
        {
            InsectActor nearest = null;
            float best = Reach * Reach;
            foreach (var actor in actors)
            {
                if (!actor.Active || actor.Alarmed || farm.VisitedInsect(actor.Site)) continue;
                Vector3 offset = Vector3.ProjectOnPlane(actor.Position - player, Vector3.up);
                float distanceSquared = offset.sqrMagnitude;
                if (distanceSquared >= best || Vector3.Dot(offset, forward) <= .66f * Mathf.Sqrt(distanceSquared)) continue;
                nearest = actor;
                best = distanceSquared;
            }
            return nearest;
        }

        internal bool Observe(FarmState farm, InsectActor actor, Vector3 rim, Vector3 player)
        {
            if (!actor.Active || actor.Alarmed || Vector3.Distance(actor.Position, rim) > .37f ||
                !farm.ObserveInsect(actor.Site)) return false;
            actor.Release(time, player);
            return true;
        }

        internal InsectActor AtSite(string id)
        {
            foreach (var actor in actors)
                if (actor.Site.id == id) return actor;
            return null;
        }
    }
}
