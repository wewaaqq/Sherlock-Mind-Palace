import flet as ft
import json
import math
from pathlib import Path

# ==========================================
# 1. 工业级数据加载模块（带诊断打印）
# ==========================================
class DataLoader:
    @staticmethod
    def load():
        file_path = Path(__file__).parent / "levels.json"
        
        print("\n" + "="*50)
        print(f"🕵️ 正在读取关卡数据...")
        print(f"📁 目标文件绝对路径: {file_path.absolute()}")
        
        if not file_path.exists():
            print(f"❌ 致命错误：找不到 levels.json 文件！")
            raise FileNotFoundError(f"找不到文件: {file_path.absolute()}")
        
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                cases = data.get("cases", [])
                print(f"✅ 成功读取！共发现 {len(cases)} 个案件。")
                for c in cases:
                    print(f"   - 案件 {c.get('id')}: {c.get('title')}")
                print("="*50 + "\n")
                return data
        except json.JSONDecodeError as e:
            print(f"❌ JSON 格式错误！请检查逗号、引号。")
            raise ValueError(f"JSON 格式错误: {e}")

try:
    GAME_DATA = DataLoader.load()
    LOAD_ERROR = None
except Exception as e:
    GAME_DATA = None
    LOAD_ERROR = str(e)


# ==========================================
# 2. 自定义文字拖拽组件
# ==========================================
class WordItem(ft.Container):
    def __init__(self, item_data, game_engine, page):
        super().__init__()
        self.item_id = item_data["id"]
        self.game_engine = game_engine
        
        self.width = 160
        self.height = 60
        self.left = item_data["x"]
        self.top = item_data["y"]
        self.original_x = item_data["x"]
        self.original_y = item_data["y"]
        self.border_radius = 8
        self.desc = item_data.get("desc", "这似乎是一个普通的物品。")
        
        self.text_control = ft.Text(
            item_data["text"], 
            size=24, 
            weight=ft.FontWeight.BOLD, 
            color=item_data["color"],
            font_family="Microsoft YaHei",
            text_align=ft.TextAlign.CENTER
        )
        
        self.center_wrapper = ft.Container(
            content=self.text_control,
            alignment=ft.Alignment.CENTER,
            expand=True
        )
        
        self.on_click = self.on_item_click

        if item_data.get("draggable", True):
            self.bgcolor = ft.Colors.with_opacity(0.15, ft.Colors.WHITE)
            self.border = ft.Border.all(1, ft.Colors.with_opacity(0.3, ft.Colors.WHITE))
            self.content = ft.GestureDetector(
                content=self.center_wrapper,
                on_pan_update=self.drag_update,
                on_pan_end=self.check_collision
            )
        else:
            self.bgcolor = ft.Colors.TRANSPARENT
            self.border = ft.Border.all(1, ft.Colors.TRANSPARENT)
            self.content = self.center_wrapper

    def on_item_click(self, e):
        self.game_engine.show_narration(self.desc)

    def drag_update(self, e: ft.DragUpdateEvent):
        self.left += e.local_delta.x
        self.top += e.local_delta.y
        self.update()

    def check_collision(self, e: ft.DragEndEvent):
        self.game_engine.check_rules(self)
        self.update()

# ==========================================
# 3. 游戏引擎类
# ==========================================
class GameEngine:
    def __init__(self, page: ft.Page):
        self.page = page
        self.current_case_index = 0
        self.words = {}
        self.current_case_data = None
        
        if LOAD_ERROR:
            self.page.add(
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.Icons.ERROR, color=ft.Colors.RED_400, size=50),
                        ft.Text("档案数据加载失败", size=30, color=ft.Colors.RED_400, weight=ft.FontWeight.BOLD),
                        ft.Text(LOAD_ERROR, size=18, color=ft.Colors.WHITE, selectable=True)
                    ], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    alignment=ft.Alignment.CENTER,
                    expand=True
                )
            )
            return

        self.intro_title = ft.Text("", size=36, weight=ft.FontWeight.BOLD, color="#2c1e16", font_family="Microsoft YaHei")
        self.intro_subtitle = ft.Text("", size=20, color="#5c4033", font_family="Microsoft YaHei", italic=True)
        self.intro_text = ft.Text("", size=18, color="#000000", font_family="Microsoft YaHei")
        
        self.start_btn = ft.Button(
            content=ft.Text("进入思维宫殿  ➔"),
            on_click=self.start_game_clicked, 
            bgcolor="#8b4513", 
            color="#f5deb3",
            height=50,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8))
        )
        
        self.intro_ui = ft.Container(
            content=ft.Column([
                self.intro_title,
                self.intro_subtitle,
                ft.Divider(color="#8b4513"),
                self.intro_text,
                ft.Container(height=20),
                self.start_btn
            ], spacing=20, alignment=ft.MainAxisAlignment.CENTER),
            bgcolor="#e0d8c8",
            padding=40,
            border_radius=10,
            width=700,
            alignment=ft.Alignment.CENTER
        )

        self.message_text = ft.Text("点击物品查看细节，拖拽物品进行组合...", size=18, color=ft.Colors.AMBER, font_family="Microsoft YaHei")
        self.reset_btn = ft.Button(
            content=ft.Text("重置本关"),
            on_click=self.reset_level, 
            bgcolor=ft.Colors.BROWN_700, 
            color=ft.Colors.WHITE
        )
        
        self.canvas = ft.Stack(expand=True) 
        
        self.game_ui = ft.Stack(
            [
                self.canvas,
                ft.Container(
                    content=ft.Row([self.reset_btn, ft.Container(content=self.message_text, width=700)]),
                    top=10, left=10,
                    bgcolor=ft.Colors.with_opacity(0.8, ft.Colors.BLACK), 
                    border_radius=8, padding=10
                )
            ],
            expand=True, visible=False
        )

        self.intro_layer = ft.Container(
            content=self.intro_ui,
            alignment=ft.Alignment.CENTER,
            expand=True
        )

        self.main_view = ft.View(
            route="/", padding=0, 
            controls=[self.intro_layer, self.game_ui]
        )
        self.page.views.append(self.main_view)
        self.load_case_data()

    def load_case_data(self):
        if self.current_case_index >= len(GAME_DATA["cases"]):
            self.intro_title.value = "全部案件告破！"
            self.intro_subtitle.value = "咨询侦探的诞生"
            self.intro_text.value = "恭喜你，你已经成功破解了思维宫殿中的所有谜题！\n你敏锐的观察力和严密的逻辑，证明了你就是真正的夏洛克。"
            self.start_btn.content.value = "重新开始探案  ➔"
        else:
            case = GAME_DATA["cases"][self.current_case_index]
            self.current_case_data = case
            self.intro_title.value = case["title"]
            self.intro_subtitle.value = case["subtitle"]
            self.intro_text.value = case["intro"]
            self.start_btn.content.value = "进入思维宫殿  ➔"
        self.page.update()

    def start_game_clicked(self, e):
        if self.current_case_index >= len(GAME_DATA["cases"]):
            self.current_case_index = 0
            self.load_case_data()
            return

        self.intro_layer.visible = False
        self.game_ui.visible = True
        self.load_level(self.current_case_index)
        self.page.update()

    def back_to_intro(self):
        self.game_ui.visible = False
        self.intro_layer.visible = True
        self.load_case_data()

    def load_level(self, index):
        self.canvas.controls.clear()
        self.words.clear()
        self.message_text.value = "点击物品查看细节，拖拽物品进行组合..."
        self.message_text.color = ft.Colors.AMBER
        self.main_view.bgcolor = self.current_case_data["background"]
        
        for item_data in self.current_case_data["items"]:
            word = WordItem(item_data, self, self.page)
            self.words[item_data["id"]] = word
            self.canvas.controls.append(word)
        self.page.update()

    def reset_level(self, e):
        self.load_level(self.current_case_index)

    def show_narration(self, desc):
        self.message_text.value = f"【线索】{desc}"
        self.message_text.color = ft.Colors.CYAN
        self.page.update()

    def check_rules(self, source_word):
        source_center_x = source_word.left + (source_word.width / 2)
        source_center_y = source_word.top + (source_word.height / 2)
        
        matched = False
        for target_id, target_word in list(self.words.items()):
            if source_word.item_id == target_id:
                continue
                
            target_center_x = target_word.left + (target_word.width / 2)
            target_center_y = target_word.top + (target_word.height / 2)
            distance = math.hypot(source_center_x - target_center_x, source_center_y - target_center_y)
            
            if distance < 120:
                if self.trigger_rule(source_word, target_word):
                    matched = True
                break
        
        if not matched:
            self.message_text.value = "这两条线索似乎不能这么组合..."
            self.message_text.color = ft.Colors.RED_400
            source_word.left = source_word.original_x
            source_word.top = source_word.original_y
            source_word.update()
            self.page.update()

    def trigger_rule(self, source_word, target_word):
        for rule in self.current_case_data["rules"]:
            s_id = source_word.item_id
            s_text = source_word.text_control.value
            t_id = target_word.item_id
            t_text = target_word.text_control.value
            
            r_source = rule["source"]
            r_target = rule["target"]
            
            is_forward = (r_source in [s_id, s_text]) and (r_target in [t_id, t_text])
            is_backward = (r_source in [t_id, t_text]) and (r_target in [s_id, s_text])
            
            if is_forward:
                self.execute_action(rule, source_word, target_word)
                return True
            elif is_backward:
                self.execute_action(rule, target_word, source_word)
                return True
        return False

    def execute_action(self, rule, source_word, target_word):
        action = rule["action"]
        self.message_text.value = f"【推理】{rule.get('message', '')}"
        self.message_text.color = ft.Colors.AMBER
        
        if action == "win":
            self.show_win_dialog(rule["message"])
            return
        elif action == "replace":
            if source_word in self.canvas.controls:
                self.canvas.controls.remove(source_word)
            if source_word.item_id in self.words:
                del self.words[source_word.item_id]
            
            target_word.text_control.value = rule["target_new_text"]
            target_word.text_control.color = rule["target_new_color"]
            
            if target_word.item_id in self.words:
                del self.words[target_word.item_id]
            target_word.item_id = rule["target_new_text"]
            self.words[rule["target_new_text"]] = target_word
            target_word.update()
            
        elif action == "spawn":
            if source_word in self.canvas.controls:
                self.canvas.controls.remove(source_word)
            if source_word.item_id in self.words:
                del self.words[source_word.item_id]
                
            if target_word in self.canvas.controls:
                self.canvas.controls.remove(target_word)
            if target_word.item_id in self.words:
                del self.words[target_word.item_id]

            desc_map = {
                "马车夫": "考虑到马车辙印，凶手极有可能是马车夫。",
                "情杀复仇": "一场因婚戒引发的复仇，这是典型的仇杀。",
                "侯波": "凶手侯波，一个受过良好教育的马车夫。",
                "毒蛇": "一条经过训练的沼泽蝰蛇，极其致命。",
                "蛇梯": "用床架和斑点带子做成的通道，供毒蛇攀爬。",
                "致命陷阱": "利用牛奶引诱毒蛇顺着带子爬上床的完美陷阱。",
                "继父的阴谋": "继父为了遗产，精心设计毒杀女儿的惊天阴谋！",
                "阿格拉宝藏": "一笔来自印度的巨额财富，引发了无数杀戮。",
                "斯茂与汤加": "独腿的斯茂，带着安达曼土著同伙汤加，极其危险。",
                "致命吹箭": "安达曼土著的致命暗器，见血封喉。",
                "复仇计划": "斯茂多年的复仇计划，誓要夺回宝藏并杀光背叛者。",
                "四签名真相": "所有的线索交汇：为了阿格拉宝藏，斯茂与同伙展开了疯狂的复仇。"
            }

            new_item_data = {
                "id": rule["spawn_id"],
                "text": rule["spawn_text"],
                "x": target_word.left,
                "y": target_word.top,
                "color": "#00fa9a", 
                "draggable": True,
                "desc": desc_map.get(rule["spawn_text"], "刚刚通过推理得出的新线索。")
            }
            new_word = WordItem(new_item_data, self, self.page)
            self.words[new_item_data["id"]] = new_word
            self.canvas.controls.append(new_word)

        self.canvas.update()
        self.page.update()

    def show_win_dialog(self, message):
        is_last_case = self.current_case_index == len(GAME_DATA["cases"]) - 1
        btn_text = "结案并返回" if is_last_case else "进入下一案"

        def close_and_next(e):
            self.page.pop_dialog()
            self.current_case_index += 1
            self.back_to_intro()

        dlg_modal = ft.AlertDialog(
            modal=True,
            title=ft.Text("案件告破！", size=24, color=ft.Colors.GREEN, font_family="Microsoft YaHei"),
            content=ft.Text(message, size=18, font_family="Microsoft YaHei"),
            actions=[ft.TextButton(btn_text, on_click=close_and_next)],
            bgcolor="#e0d8c8"
        )
        self.page.show_dialog(dlg_modal)

def main(page: ft.Page):
    page.title = "夏洛克的思维宫殿 - Mind Palace" 
    page.window_width = 1000
    page.window_height = 700
    page.theme_mode = ft.ThemeMode.DARK
    GameEngine(page)

if __name__ == "__main__":
    ft.run(main)
