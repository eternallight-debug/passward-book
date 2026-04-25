import json
import os
import base64
import tkinter as tk
from tkinter import messagebox
import pyperclip
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes

# -------------------------- 加密核心 --------------------------
def pwd_to_key(master_pwd: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=500000
    )
    return base64.urlsafe_b64encode(kdf.derive(master_pwd.encode("utf-8")))

def encrypt(plain_text: str, master_pwd: str) -> dict:
    salt = os.urandom(16)
    key = pwd_to_key(master_pwd, salt)
    cipher = Fernet(key)
    enc_data = cipher.encrypt(plain_text.encode()).decode()
    return {"salt": base64.b64encode(salt).decode(), "data": enc_data}

def decrypt(enc_obj: dict, master_pwd: str) -> str | None:
    try:
        salt = base64.b64decode(enc_obj["salt"])
        key = pwd_to_key(master_pwd, salt)
        cipher = Fernet(key)
        return cipher.decrypt(enc_obj["data"].encode()).decode()
    except:
        return None

# -------------------------- 本地存储 --------------------------
DB_FILE = "pass_data.json"
def load_db():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_db(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# -------------------------- 最终完美版 --------------------------
class PasswordManager:
    def __init__(self, root):
        self.root = root
        self.root.overrideredirect(True)
        self.root.geometry("720x420")
        self.root.configure(bg="#f3f4f6")

        self.dx = 0
        self.dy = 0
        self.root.bind("<Button-1>", self.drag_start)
        self.root.bind("<B1-Motion>", self.drag_move)

        self.font_normal = ("微软雅黑", 11)
        self.font_btn = ("微软雅黑", 12)
        self.bg_main = "#f3f4f6"
        self.bg_card = "#ffffff"

        # 右上角关闭叉号
        self.close_btn = tk.Button(
            root, text="×", font=("微软雅黑", 18),
            fg="#444", bg=self.bg_main, relief=tk.FLAT,
            command=self.close_window
        )
        self.close_btn.place(x=685, y=5, width=30, height=30)

        # 顶部按钮
        self.frame_top = tk.Frame(root, bg=self.bg_main)
        self.frame_top.place(x=30, y=30, width=600, height=80)

        tk.Button(self.frame_top, text="存入密码", command=self.show_save_area,
                  font=self.font_btn, width=12, height=2, bg="#e5e7eb", relief=tk.FLAT).place(x=20, y=15)
        tk.Button(self.frame_top, text="取出密码", command=self.show_get_area,
                  font=self.font_btn, width=12, height=2, bg="#e5e7eb", relief=tk.FLAT).place(x=180, y=15)
        tk.Button(self.frame_top, text="修改/删除", command=self.show_edit_area,
                  font=self.font_btn, width=12, height=2, bg="#e5e7eb", relief=tk.FLAT).place(x=340, y=15)

        self.frame_content = tk.Frame(root, bg=self.bg_card)
        self.frame_content.place(x=30, y=120, width=660, height=270)

        self.clear_content()

    def close_window(self):
        self.root.destroy()

    def drag_start(self, e):
        self.dx = e.x
        self.dy = e.y
    def drag_move(self, e):
        x = self.root.winfo_x() + e.x - self.dx
        y = self.root.winfo_y() + e.y - self.dy
        self.root.geometry(f"+{x}+{y}")

    def clear_content(self):
        for widget in self.frame_content.winfo_children():
            widget.destroy()

    # ========== 存入区域 ==========
    def show_save_area(self):
        self.clear_content()
        c = self.frame_content

        tk.Label(c, text="名称备注", font=self.font_normal, bg=self.bg_card).place(x=40, y=30)
        self.ent_name = tk.Entry(c, font=self.font_normal)
        self.ent_name.place(x=130, y=30, width=300, height=30)

        tk.Label(c, text="账号密码", font=self.font_normal, bg=self.bg_card).place(x=40, y=80)
        self.ent_pwd = tk.Entry(c, font=self.font_normal, show="●")
        self.ent_pwd.place(x=130, y=80, width=300, height=30)
        self.eye1 = tk.Button(c, text="👁", command=lambda: self.toggle_pwd(self.ent_pwd), relief=tk.FLAT, bg="#eee")
        self.eye1.place(x=435, y=80, width=30, height=30)

        tk.Label(c, text="主密码", font=self.font_normal, bg=self.bg_card).place(x=40, y=130)
        self.ent_master = tk.Entry(c, font=self.font_normal, show="●")
        self.ent_master.place(x=130, y=130, width=300, height=30)
        self.eye2 = tk.Button(c, text="👁", command=lambda: self.toggle_pwd(self.ent_master), relief=tk.FLAT, bg="#eee")
        self.eye2.place(x=435, y=130, width=30, height=30)

        tk.Button(c, text="确认加密保存", command=self.do_save, font=self.font_btn, bg="#d1fae5", relief=tk.FLAT).place(x=220, y=190)

    def toggle_pwd(self, entry):
        entry.config(show="" if entry["show"] == "●" else "●")

    def do_save(self):
        name = self.ent_name.get().strip()
        pwd = self.ent_pwd.get()
        master = self.ent_master.get()
        if not name or not pwd or not master:
            messagebox.showwarning("提示", "全部内容不能为空")
            return
        db = load_db()
        db[name] = encrypt(pwd, master)
        save_db(db)
        messagebox.showinfo("完成", "已加密储存")
        self.show_save_area()

    # ========== 取出区域 ==========
    def show_get_area(self):
        self.clear_content()
        c = self.frame_content
        db = load_db()

        tk.Label(c, text="选择项目", font=self.font_normal, bg=self.bg_card).place(x=20, y=15)
        self.lb_get = tk.Listbox(c, font=self.font_normal)
        self.lb_get.place(x=20, y=40, width=200, height=200)
        for k in db:
            self.lb_get.insert(tk.END, k)

        tk.Label(c, text="输入主密码", font=self.font_normal, bg=self.bg_card).place(x=240, y=40)
        self.ent_get_master = tk.Entry(c, font=self.font_normal, show="●")
        self.ent_get_master.place(x=240, y=70, width=220, height=30)
        eye = tk.Button(c, text="👁", command=lambda: self.toggle_pwd(self.ent_get_master), relief=tk.FLAT, bg="#eee")
        eye.place(x=470, y=70, width=30, height=30)

        tk.Button(c, text="解密查看", command=self.do_get, bg="#dbeafe", relief=tk.FLAT).place(x=240, y=115)

        tk.Label(c, text="密码结果", font=self.font_normal, bg=self.bg_card).place(x=240, y=160)
        self.res_get = tk.Entry(c, font=self.font_normal)
        self.res_get.place(x=240, y=190, width=220, height=30)
        tk.Button(c, text="复制", command=self.copy_res, bg="#e9d5ff", relief=tk.FLAT).place(x=470, y=190, width=40, height=30)

    def do_get(self):
        db = load_db()
        sel = self.lb_get.curselection()
        if not sel:
            messagebox.showwarning("提示", "请先选择项目")
            return
        name = self.lb_get.get(sel)
        master = self.ent_get_master.get()
        pwd = decrypt(db[name], master)
        self.res_get.delete(0, tk.END)
        self.res_get.insert(0, pwd if pwd else "主密码错误")

    def copy_res(self):
        text = self.res_get.get().strip()
        if text and text != "主密码错误":
            pyperclip.copy(text)
            messagebox.showinfo("成功", "已复制")

    # ========== 修改删除区域 ==========
    def show_edit_area(self):
        self.clear_content()
        c = self.frame_content
        db = load_db()

        tk.Label(c, text="选择项目", font=self.font_normal, bg=self.bg_card).place(x=20, y=15)
        self.lb_edit = tk.Listbox(c, font=self.font_normal)
        self.lb_edit.place(x=20, y=40, width=200, height=200)
        for k in db:
            self.lb_edit.insert(tk.END, k)

        tk.Button(c, text="删除选中", command=self.del_item, bg="#fecdd3", relief=tk.FLAT).place(x=240, y=70)
        tk.Button(c, text="更新密码", command=self.upd_item, bg="#dbeafe", relief=tk.FLAT).place(x=240, y=120)

    def del_item(self):
        sel = self.lb_edit.curselection()
        if not sel: return
        name = self.lb_edit.get(sel)
        db = load_db()
        del db[name]
        save_db(db)
        messagebox.showinfo("完成", "已删除")
        self.show_edit_area()

    def upd_item(self):
        sel = self.lb_edit.curselection()
        if not sel: return
        name = self.lb_edit.get(sel)
        from tkinter import simpledialog
        new_pwd = simpledialog.askstring("更新", "输入新密码", show="*")
        master = simpledialog.askstring("验证", "输入主密码", show="*")
        if new_pwd and master:
            db = load_db()
            db[name] = encrypt(new_pwd, master)
            save_db(db)
            messagebox.showinfo("完成", "已更新")

if __name__ == "__main__":
    root = tk.Tk()
    app = PasswordManager(root)
    root.mainloop()
