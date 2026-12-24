// Box projector: finds the opaque surface under the pixel, so rings and cracks follow stairs, rubble and slopes.
#include "res://vfx/shaders/fx.gdshaderinc"
instance uniform vec4 fx_t = vec4(0.0, 1.0, 0.0, 0.0);      // birth, life, seed, kind
instance uniform vec4 fx_c : source_color = vec4(1.0, 0.5, 0.2, 1.0);
instance uniform vec4 fx_p = vec4(1.0);                      // effect parameters
#define GROUND(l, up) vec4 _w = SCENE_Q; vec3 vpos = _w.xyz / _w.w; vec3 wpos = (INV_VIEW_MATRIX * vec4(vpos, 1.0)).xyz; vec3 rel = wpos - MODEL_MATRIX[3].xyz; vec3 l = vec3(dot(rel, MODEL_MATRIX[0].xyz) / dot(MODEL_MATRIX[0].xyz, MODEL_MATRIX[0].xyz), dot(rel, MODEL_MATRIX[1].xyz) / dot(MODEL_MATRIX[1].xyz, MODEL_MATRIX[1].xyz), dot(rel, MODEL_MATRIX[2].xyz) / dot(MODEL_MATRIX[2].xyz, MODEL_MATRIX[2].xyz)); vec3 gn = normalize(cross(dFdy(wpos), dFdx(wpos))); float up = smoothstep(0.30, 0.70, abs(gn.y)); if (abs(l.x) > 0.5 || abs(l.y) > 0.5 || abs(l.z) > 0.5) { discard; }
