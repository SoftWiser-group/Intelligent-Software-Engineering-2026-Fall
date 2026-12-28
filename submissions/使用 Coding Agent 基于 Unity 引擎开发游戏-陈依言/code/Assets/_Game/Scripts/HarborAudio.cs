using System;
using UnityEngine;

namespace SproutHarbor
{
    internal enum HarborCue
    {
        Grass, Soil, Snow, Puddle, Water, Harvest, Coins, Hoe, Wood, Door, Furniture, NetSwish, InsectSeen,
        FloatSplash, FishBite, FishLanded
    }

    internal sealed class HarborAudio
    {
        const string EffectsPreference = "harbor.sound-effects";
        const string AmbiencePreference = "harbor.ambience";

        readonly AudioSource source;
        readonly Cue[] cues;
        readonly int[] played;
        readonly Loop river, birds, insects, rain;
        readonly AudioLowPassFilter rainFilter;

        [Serializable] sealed class Config
        {
            public Entry[] cues;
            public Bed river, birds, insects, rain;
        }
        [Serializable] sealed class Entry { public string id; public string[] clips; public float gain; }
        [Serializable] sealed class Bed { public string clip; public float gain; }

        sealed class Cue
        {
            internal AudioClip[] Clips;
            internal float Gain;
            internal int Next;
        }

        sealed class Loop
        {
            const float Silence = .002f;

            internal AudioSource Source { get; }
            readonly float gain;

            internal Loop(Transform parent, string name, Bed bed)
            {
                if (bed == null || string.IsNullOrEmpty(bed.clip) || !(bed.gain > 0 && bed.gain <= 1))
                    throw new InvalidOperationException("Invalid harbor ambience bed " + name);
                gain = bed.gain;
                Source = CreateSource(parent, name);
                Source.clip = LoadClip(bed.clip);
                Source.loop = true;
                Source.volume = 0;
            }

            internal void Mix(float weight, float blend)
            {
                Source.volume = Mathf.Lerp(Source.volume, weight * gain, blend);
                if (Source.isPlaying)
                {
                    if (weight == 0 && Source.volume < Silence) Stop();
                }
                else if (Source.volume >= Silence) Source.Play();
            }

            internal void Stop()
            {
                Source.Stop();
                Source.volume = 0;
            }
        }

        internal bool EffectsEnabled { get; private set; }
        internal bool AmbienceEnabled { get; private set; }
        internal bool Playing => source.isPlaying;
        internal int Count(HarborCue cue) => played[(int)cue];

        internal HarborAudio(Transform parent)
        {
            var resource = Resources.Load<TextAsset>("HarborSounds");
            var config = resource ? JsonUtility.FromJson<Config>(resource.text) : null;
            cues = new Cue[Enum.GetValues(typeof(HarborCue)).Length];
            played = new int[cues.Length];
            if (config?.cues == null || config.cues.Length != cues.Length)
                throw new InvalidOperationException("The harbor sound catalogue requires one entry per cue.");

            foreach (var entry in config.cues)
            {
                if (entry == null || !Enum.TryParse(entry.id, out HarborCue key) || !Enum.IsDefined(typeof(HarborCue), key) ||
                    cues[(int)key] != null || !(entry.gain > 0 && entry.gain <= 1f) ||
                    entry.clips == null || entry.clips.Length == 0)
                    throw new InvalidOperationException("Invalid sound cue " + entry?.id);

                var clips = new AudioClip[entry.clips.Length];
                for (int i = 0; i < clips.Length; i++)
                    clips[i] = LoadClip(entry.clips[i]);
                cues[(int)key] = new Cue { Clips = clips, Gain = entry.gain };
            }

            source = CreateSource(parent, "Harbor sound effects");
            source.volume = .7f;
            river = new Loop(parent, "Harbor river ambience", config.river);
            birds = new Loop(parent, "Harbor birds ambience", config.birds);
            insects = new Loop(parent, "Harbor night ambience", config.insects);
            rain = new Loop(parent, "Harbor rain ambience", config.rain);
            rainFilter = rain.Source.gameObject.AddComponent<AudioLowPassFilter>();
            rainFilter.cutoffFrequency = 12000f;
            EffectsEnabled = PlayerPrefs.GetInt(EffectsPreference, 1) != 0;
            AmbienceEnabled = PlayerPrefs.GetInt(AmbiencePreference, EffectsEnabled ? 1 : 0) != 0;
        }

        static AudioSource CreateSource(Transform parent, string name)
        {
            var node = new GameObject(name, typeof(AudioSource));
            node.transform.SetParent(parent, false);
            var audio = node.GetComponent<AudioSource>();
            audio.playOnAwake = false;
            audio.spatialBlend = 0f;
            return audio;
        }

        static AudioClip LoadClip(string name)
        {
            var clip = Resources.Load<AudioClip>("HarborSounds/" + name);
            if (!clip) throw new InvalidOperationException("Missing harbor clip " + name);
            return clip;
        }

        internal void SetEffects(bool enabled, bool remember)
        {
            EffectsEnabled = enabled;
            if (!enabled) source.Stop();
            if (remember) SavePreferences();
        }

        internal void SetAmbience(bool enabled, bool remember)
        {
            AmbienceEnabled = enabled;
            if (!enabled)
            {
                river.Stop();
                birds.Stop();
                insects.Stop();
                rain.Stop();
            }
            if (remember) SavePreferences();
        }

        void SavePreferences()
        {
            PlayerPrefs.SetInt(EffectsPreference, EffectsEnabled ? 1 : 0);
            PlayerPrefs.SetInt(AmbiencePreference, AmbienceEnabled ? 1 : 0);
            PlayerPrefs.Save();
        }

        internal void UpdateAmbience(HarborWorld world, FarmState farm, Vector3 player, float dt)
        {
            if (!AmbienceEnabled) return;
            float blend = 1f - Mathf.Exp(-dt * 4f);
            bool indoors = world.Cottage.Active;
            var date = FarmCalendar.On(farm.day);
            bool raining = date.Rain;
            float night = HarborDayNightLighting.NightWeight(FarmClock.Dawn + farm.minutesSinceDawn);
            bool winter = date.Snow > 0f;

            // For a long river, listen to the nearest stretch rather than to one point on the bank.
            const float ShoreX = 8.5f;
            float nearBank = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(1.5f, 8.2f, ShoreX - player.x));
            river.Source.panStereo = world.View.transform.right.x * .34f;
            river.Mix(indoors ? 0f : nearBank * (raining ? .66f : 1f), blend);

            float wildlife = indoors ? 0f : raining ? .18f : 1f;
            birds.Mix(wildlife * (1f - night) * (winter ? .22f : 1f), blend);
            insects.Mix(winter ? 0f : wildlife * night, blend);
            rainFilter.cutoffFrequency = Mathf.Lerp(rainFilter.cutoffFrequency, indoors ? 950f : 12000f, blend);
            rain.Mix(raining ? (indoors ? .36f : 1f) : 0f, blend);
        }

        internal void Play(HarborCue key)
        {
            if (!EffectsEnabled) return;
            int id = (int)key;
            var cue = cues[id];
            source.PlayOneShot(cue.Clips[cue.Next], cue.Gain);
            cue.Next = (cue.Next + 1) % cue.Clips.Length;
            played[id]++;
        }
    }
}
