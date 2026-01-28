import bpy
import os
import math
from mathutils import Vector

# ==========================================
# ⚙️ 사용자 설정 (CONFIGURATION)
# ==========================================
desktop_path = os.path.join(os.path.expanduser("~"), "Desktop")
EXPORT_DIR = os.path.join(desktop_path, "Optimized_GLB_Fixed")

# [중요] 좌표계 보정 설정
# True: 모델을 X축으로 -90도 회전시킵니다. (모델이 엎어져 나올 때 사용)
# False: 블렌더 보이는 그대로 내보냅니다.
FIX_ROTATION = True 

SIZE_LARGE = 10.0   
SIZE_MEDIUM = 2.0   

RATIO_LARGE = 0.05  
RATIO_MEDIUM = 0.1  
RATIO_SMALL = 0.25   

KEEP_CHANGES_IN_SCENE = True

# ==========================================
# 🛠️ 함수 정의
# ==========================================

def get_diagonal(obj):
    bbox_corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return (bbox_corners[6] - bbox_corners[0]).length

def fix_orientation(obj):
    """
    [좌표계 보정] X축으로 -90도 회전 후 회전값 적용(Apply)
    블렌더(Z-Up) -> GLB(Y-Up) 변환 시 축 문제가 생길 때 사용
    """
    print(f"   [Fix] Rotating -90 degrees on X axis...")
    
    # 1. 현재 회전값 초기화 (안전장치)
    obj.rotation_euler = (0, 0, 0)
    
    # 2. X축 -90도 회전 (라디안 단위)
    # 상황에 따라 math.radians(90)으로 변경해야 할 수도 있습니다.
    obj.rotation_euler[0] = math.radians(-90) 
    
    # 3. 회전값 적용 (Apply Rotation) -> 데이터 자체를 변경
    # Context Override 사용 (안전하게 처리)
    if bpy.app.version >= (3, 2, 0):
        with bpy.context.temp_override(active_object=obj, selected_editable_objects=[obj]):
            bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    else:
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)

def optimize_object(obj):
    # 1. 객체 보이게 설정
    obj.hide_viewport = False
    obj.hide_set(False)
    
    # 2. 선택 및 활성화
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    
    # 3. [좌표계 보정] 사용자가 설정했다면 실행
    if FIX_ROTATION:
        fix_orientation(obj)

    # 4. Scale Apply (크기 계산 전 필수)
    if bpy.app.version >= (3, 2, 0):
        with bpy.context.temp_override(active_object=obj, selected_editable_objects=[obj]):
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    else:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    
    # 5. 크기 측정 및 비율 설정
    size = get_diagonal(obj)
    ratio = 1.0
    mode = "None"
    
    if size >= SIZE_LARGE:
        ratio = RATIO_LARGE
        mode = "Large"
    elif size >= SIZE_MEDIUM:
        ratio = RATIO_MEDIUM
        mode = "Medium"
    else:
        ratio = RATIO_SMALL
        mode = "Small"
        
    print(f"[{obj.name}] Size: {size:.2f}m -> Mode: {mode}, Ratio: {ratio}")

    # 6. Modifier 추가 및 적용
    mod = obj.modifiers.new(name="BatchOptimize", type='DECIMATE')
    mod.ratio = ratio
    
    if bpy.app.version >= (3, 2, 0):
        with bpy.context.temp_override(active_object=obj, selected_editable_objects=[obj]):
            bpy.ops.object.modifier_apply(modifier="BatchOptimize")
    else:
        bpy.ops.object.modifier_apply(modifier="BatchOptimize")


def main():
    if not os.path.exists(EXPORT_DIR):
        os.makedirs(EXPORT_DIR)
        print(f"📁 폴더 생성됨: {EXPORT_DIR}")

    if bpy.context.active_object and bpy.context.active_object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')

    selection = bpy.context.selected_objects
    
    if not selection:
        print("❌ 선택된 객체가 없습니다.")
        return

    print(f"=== 작업 시작: {len(selection)}개 객체 ===")

    bpy.ops.object.select_all(action='DESELECT')

    for obj in selection:
        if obj.type != 'MESH':
            continue

        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj 

        # --- 최적화 및 좌표 보정 ---
        try:
            optimize_object(obj)
        except Exception as e:
            print(f"⚠️ [Error] {obj.name} 처리 실패: {e}")
            obj.select_set(False)
            continue

        # --- GLB 내보내기 ---
        clean_name = obj.name.replace(".", "_") 
        filepath = os.path.join(EXPORT_DIR, f"{clean_name}.glb")
        
        try:
            bpy.ops.export_scene.gltf(
                filepath=filepath,
                use_selection=True,
                export_format='GLB',
                export_apply=True,
                # [중요] GLB 내보내기 시 좌표계 옵션
                # export_yup=True가 기본값입니다. (블렌더 Z -> GLB Y 자동변환)
                # 만약 위에서 수동으로 회전(FIX_ROTATION)을 했다면 이 옵션과 상호작용을 고려해야 합니다.
                export_yup=True 
            )
            print(f"   Exported: {filepath}")
        except Exception as e:
            print(f"⚠️ [Error] Export 실패 ({clean_name}): {e}")

        obj.select_set(False)

    if KEEP_CHANGES_IN_SCENE:
        for obj in selection:
            if obj: obj.select_set(True)
        if selection and selection[0]:
            bpy.context.view_layer.objects.active = selection[0]

    print("\n=== 모든 작업 완료 ===")

if __name__ == "__main__":
    main()
