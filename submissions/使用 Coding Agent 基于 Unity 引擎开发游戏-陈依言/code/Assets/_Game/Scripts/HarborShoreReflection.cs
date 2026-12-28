using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    internal enum ShoreReflectionMode { Off, Vibe, Spec }

    [DefaultExecutionOrder(900)]
    internal sealed class HarborShoreReflection : MonoBehaviour
    {
        [Serializable]
        sealed class Catalog
        {
            public Patch[] water;
        }

        [Serializable]
        struct Patch
        {
            public float x, z, width, length;
        }

        const int CaptureRenderer = 1;
        const float CaptureInterval = 1f / 15f;
        const float ClipOffset = .012f;
        static readonly int TextureId = Shader.PropertyToID("_HarborShoreMap");
        static readonly int MatrixId = Shader.PropertyToID("_HarborShoreVP");
        static readonly int ReadyId = Shader.PropertyToID("_HarborShoreReady");
        static readonly int ModeId = Shader.PropertyToID("_HarborShoreMode");
        static readonly int GridId = Shader.PropertyToID("_HarborShoreGrid");

        readonly UniversalRenderPipeline.SingleCameraRequest request = new();
        readonly Plane[] frustum = new Plane[6];
        Bounds[] water;
        Camera view, mirror;
        RenderTexture target;
        float surfaceY;
        int sourceLayer, lastDay = -1;
        string lastStyle;
        float lastAspect, lastSize, lastFov;
        Vector3 lastEye;
        Quaternion lastRotation;
        double nextCapture;
        bool available, dirty = true;

        internal ShoreReflectionMode Mode { get; private set; }
        internal int Captures { get; private set; }
        internal RenderTexture Target => target;
        internal int SourceLayer => sourceLayer;

        internal void Initialize(Camera playerView, float planeY)
        {
            view = playerView;
            surfaceY = planeY;
            sourceLayer = LayerMask.NameToLayer("Shore Reflection");
            if (sourceLayer < 0) throw new InvalidOperationException("Missing Shore Reflection layer");

            var asset = Resources.Load<TextAsset>("ShoreReflection");
            var catalog = asset ? JsonUtility.FromJson<Catalog>(asset.text) : null;
            if (catalog?.water == null || catalog.water.Length == 0)
                throw new InvalidOperationException("Missing near-shore reflection coverage");
            water = new Bounds[catalog.water.Length];
            for (int i = 0; i < water.Length; i++)
            {
                var patch = catalog.water[i];
                water[i] = new Bounds(new Vector3(patch.x, surfaceY, patch.z),
                    new Vector3(patch.width, .04f, patch.length));
            }
            Shader.SetGlobalFloat(ReadyId, 0f);
            Shader.SetGlobalFloat(ModeId, 0f);
        }

        internal void Mark(Renderer item) => item.gameObject.layer = sourceLayer;

        internal void Select(ShoreReflectionMode mode)
        {
            if (mode == Mode) return;
            Mode = mode;
            dirty = true;
            Shader.SetGlobalFloat(ModeId, (float)mode);
            if (mode == ShoreReflectionMode.Off)
            {
                available = false;
                Shader.SetGlobalFloat(ReadyId, 0f);
            }
        }

        internal void SetDay(int day)
        {
            if (day == lastDay) return;
            lastDay = day;
            dirty = true;
        }

        void OnEnable() => RenderPipelineManager.beginCameraRendering += BeforeCamera;

        void BeforeCamera(ScriptableRenderContext context, Camera camera)
        {
            Shader.SetGlobalFloat(ReadyId, available && camera == view ? 1f : 0f);
        }

        void LateUpdate() => Refresh(false);

        internal bool Refresh(bool immediate)
        {
            if (Mode == ShoreReflectionMode.Off || !view || !view.isActiveAndEnabled ||
                view.transform.position.y <= surfaceY + .08f || !InSight())
            {
                available = false;
                Shader.SetGlobalFloat(ReadyId, 0f);
                return false;
            }

            var eye = view.transform.position;
            var rotation = view.transform.rotation;
            float aspect = view.aspect;
            var look = HarborSceneLooks.Current.id;
            double seconds = Time.unscaledTimeAsDouble;
            bool cameraCut = (eye - lastEye).sqrMagnitude > .58f ||
                Quaternion.Angle(lastRotation, rotation) > 5f ||
                Mathf.Abs(view.orthographicSize - lastSize) > .26f ||
                Mathf.Abs(view.fieldOfView - lastFov) > 1f || Mathf.Abs(aspect - lastAspect) > .02f;
            if (!immediate && available && !dirty && !cameraCut && look == lastStyle && seconds < nextCapture)
                return true;

            bool fineCapture = Mode == ShoreReflectionMode.Spec && !Application.isMobilePlatform;
            float scale = fineCapture ? .375f : .25f;
            int limit = fineCapture ? 640 : 400;
            int width = Mathf.Clamp(Mathf.RoundToInt(view.pixelWidth * scale), 128, limit);
            int height = Mathf.Clamp(Mathf.RoundToInt(width / aspect), 72, limit);
            PrepareTarget(width, height);
            mirror.cullingMask = view.cullingMask & (1 << sourceLayer);
            mirror.orthographic = view.orthographic;
            mirror.orthographicSize = view.orthographicSize;
            mirror.fieldOfView = view.fieldOfView;
            mirror.aspect = aspect;
            mirror.nearClipPlane = .04f;
            mirror.farClipPlane = Mathf.Min(view.farClipPlane, 64f);

            var virtualEye = new Vector3(eye.x, 2f * surfaceY - eye.y, eye.z);
            var forward = Vector3.Reflect(view.transform.forward, Vector3.up);
            var up = Vector3.Reflect(view.transform.up, Vector3.up);
            // Both the shore and the receiver use this proper camera rotation.
            mirror.transform.SetPositionAndRotation(virtualEye, Quaternion.LookRotation(forward, up));
            mirror.ResetProjectionMatrix();
            Matrix4x4 worldToView = mirror.worldToCameraMatrix;
            Vector3 normal = worldToView.MultiplyVector(Vector3.up);
            Vector3 point = worldToView.MultiplyPoint3x4(new Vector3(0, surfaceY + ClipOffset, 0));
            mirror.projectionMatrix = mirror.CalculateObliqueMatrix(
                new Vector4(normal.x, normal.y, normal.z, -Vector3.Dot(normal, point)));

            if (!RenderPipeline.SupportsRenderRequest(mirror, request))
            {
                available = false;
                return false;
            }

            Shader.SetGlobalTexture(TextureId, Texture2D.blackTexture);
            RenderPipeline.SubmitRenderRequest(mirror, request);
            Shader.SetGlobalTexture(TextureId, target);
            Shader.SetGlobalMatrix(MatrixId, mirror.projectionMatrix * worldToView);
            Shader.SetGlobalVector(GridId, new Vector4(1f / width, 1f / height, surfaceY, 0));
            available = true;
            dirty = false;
            Captures++;
            lastEye = eye;
            lastRotation = rotation;
            lastSize = view.orthographicSize;
            lastFov = view.fieldOfView;
            lastAspect = aspect;
            lastStyle = look;
            nextCapture = seconds + CaptureInterval;
            return true;
        }

        bool InSight()
        {
            Matrix4x4 vp = view.projectionMatrix * view.worldToCameraMatrix;
            GeometryUtility.CalculateFrustumPlanes(vp, frustum);
            foreach (var patch in water)
            {
                if (!GeometryUtility.TestPlanesAABB(frustum, patch)) continue;
                var lower = Vector2.one;
                var upper = Vector2.zero;
                for (int i = 0; i < 4; i++)
                {
                    float x = (i & 1) == 0 ? patch.min.x : patch.max.x;
                    float z = (i & 2) == 0 ? patch.min.z : patch.max.z;
                    Vector4 clip = vp * new Vector4(x, surfaceY, z, 1);
                    if (clip.w <= .001f) return true;
                    var uv = new Vector2(.5f + .5f * clip.x / clip.w, .5f + .5f * clip.y / clip.w);
                    lower = Vector2.Min(lower, uv);
                    upper = Vector2.Max(upper, uv);
                }
                float spanX = Mathf.Max(0, Mathf.Clamp01(upper.x) - Mathf.Clamp01(lower.x));
                float spanY = Mathf.Max(0, Mathf.Clamp01(upper.y) - Mathf.Clamp01(lower.y));
                if (spanX * spanY >= (available ? .007f : .011f)) return true;
            }
            return false;
        }

        void PrepareTarget(int width, int height)
        {
            if (!mirror)
            {
                var holder = new GameObject("River shore reflection") { hideFlags = HideFlags.HideAndDontSave };
                holder.transform.SetParent(transform, false);
                mirror = holder.AddComponent<Camera>();
                mirror.enabled = false;
                mirror.cameraType = CameraType.Reflection;
                mirror.clearFlags = CameraClearFlags.SolidColor;
                mirror.backgroundColor = Color.clear;
                mirror.allowHDR = false;
                mirror.allowMSAA = false;
                mirror.allowDynamicResolution = false;
                mirror.useOcclusionCulling = false;
                var data = mirror.GetUniversalAdditionalCameraData();
                data.SetRenderer(CaptureRenderer);
                data.renderShadows = false;
                data.renderPostProcessing = false;
                data.requiresDepthTexture = false;
                data.requiresColorTexture = false;
                data.allowXRRendering = false;
                data.volumeLayerMask = 0;
            }

            // The first capture can create the pipeline before the main view renders.
            if (VolumeManager.instance.isInitialized)
                mirror.SetVolumeFrameworkUpdateMode(VolumeFrameworkUpdateMode.ViaScripting);
            if (target && target.width == width && target.height == height && target.IsCreated()) return;
            ReleaseTarget();
            target = new RenderTexture(width, height, 24, RenderTextureFormat.ARGB32)
            {
                name = "River shore RGBA",
                hideFlags = HideFlags.HideAndDontSave,
                filterMode = FilterMode.Bilinear,
                wrapMode = TextureWrapMode.Clamp
            };
            target.Create();
            request.destination = target;
        }

        void ReleaseTarget()
        {
            request.destination = null;
            if (!target) return;
            target.Release();
            Destroy(target);
            target = null;
        }

        void OnDisable()
        {
            RenderPipelineManager.beginCameraRendering -= BeforeCamera;
            available = false;
            Shader.SetGlobalFloat(ReadyId, 0f);
            Shader.SetGlobalTexture(TextureId, null);
            ReleaseTarget();
            if (mirror) Destroy(mirror.gameObject);
            mirror = null;
        }
    }
}
