import tkinter as tk
from tkinter import font, messagebox
import re
from collections import defaultdict
import ast  # Abstract Syntax Tree for safe exponent evaluation
from fractions import Fraction
from itertools import chain, combinations

try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False

# --- Custom Widgets ---
class StyledButton(tk.Canvas):
    """A custom button with rounded corners, text, and hover effects."""
    def __init__(self, parent, text, command, **kwargs):
        self.bg_color = kwargs.get("bg", "#F881F4")
        self.hover_color = kwargs.get("hover_color", "#9015E7")
        self.fg_color = kwargs.get("fg", "white")
        self.font = kwargs.get("font", ("Helvetica", 12))
        self.width = kwargs.get("width", 150)
        self.height = kwargs.get("height", 50)
        self.corner_radius = self.height / 2
        
        super().__init__(parent, width=self.width, height=self.height, bg=parent.cget("bg"),
                         bd=0, highlightthickness=0)
        
        self.command = command
        self.tag_id = self.create_rounded_rect(0, 0, self.width, self.height, self.corner_radius, fill=self.bg_color, outline="")
        self.text_id = self.create_text(self.width/2, self.height/2, text=text, fill=self.fg_color, font=self.font)
        
        self.bind("<Enter>", self.on_enter)
        self.bind("<Leave>", self.on_leave)
        self.bind("<Button-1>", self.on_click)

    def create_rounded_rect(self, x1, y1, x2, y2, r, **kwargs):
        points = [x1+r, y1, x1+r, y1, x2-r, y1, x2-r, y1, x2, y1, x2, y1+r, x2, y1+r, x2, y2-r,
                  x2, y2-r, x2, y2, x2-r, y2, x2-r, y2, x1+r, y2, x1+r, y2, x1, y2, x1, y2-r,
                  x1, y2-r, x1, y1+r, x1, y1+r, x1, y1]
        return self.create_polygon(points, **kwargs, smooth=True)

    def on_enter(self, event):
        self.itemconfig(self.tag_id, fill=self.hover_color)
        self.config(cursor="hand2")
    def on_leave(self, event):
        self.itemconfig(self.tag_id, fill=self.bg_color)
        self.config(cursor="")
    def on_click(self, event):
        if self.command:
            self.command()

class HelpTooltip:
    """Creates a tooltip for a given widget."""
    def __init__(self, widget, text):
        self.widget, self.text, self.tooltip_window = widget, text, None
        self.widget.bind("<Enter>", self.show_tooltip)
        self.widget.bind("<Leave>", self.hide_tooltip)

    def show_tooltip(self, event):
        x, y = 0, 0
        try:
            bbox = self.widget.bbox("insert")
            if bbox:
                x, y, _, _ = bbox
        except tk.TclError:
            pass
            
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 25
        self.tooltip_window = tk.Toplevel(self.widget)
        self.tooltip_window.wm_overrideredirect(True)
        self.tooltip_window.wm_geometry(f"+{x}+{y}")
        label = tk.Label(self.tooltip_window, text=self.text, justify='left',
                         background="#FFFFE0", relief='solid', borderwidth=1,
                         font=("Helvetica", "10", "normal"), padx=8, pady=5, fg="black")
        label.pack(ipadx=1)

    def hide_tooltip(self, event):
        if self.tooltip_window:
            self.tooltip_window.destroy()
        self.tooltip_window = None

# --- Main Application Classes ---
class ModernMathGUI(tk.Tk):
    """ Main application class."""
    def __init__(self):
        super().__init__()
        self.title("TCS Proof Assistant")
        self.geometry("1100x800")
        self.configure(bg="#2C3E50")
        self.colors = { 
            "bg_dark": "#F17EED", "bg_light": "#FFFFFF", "bg_content": "#F8F9FA", 
            "text_light": "#ECF0F1", "text_dark": "#7B1FC6", "accent_primary": "#7711C9", 
            "accent_hover": "#5D1DCC", "accent_secondary": "#601ABC", 
            "accent_secondary_hover": "#811FD1", "code_bg": "#ECF0F1", 
            "conclusion_text_fail": "#C0392B", "conclusion_text_success": "#27AE60",
            "success_bg": "#E8F5E9", "failure_bg": "#FFEBEE"
        }
        self.fonts = { "title": ("Helvetica", 32, "bold"), "h1": ("Helvetica", 24, "bold"), "h2": ("Helvetica", 18, "bold"), "body": ("Helvetica", 12), "button": ("Helvetica", 14, "bold"), "code": ("Consolas", 12), "code_bold": ("Consolas", 12, "bold") }
        container = tk.Frame(self, bg=self.colors["bg_dark"])
        container.pack(side="top", fill="both", expand=True)
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)
        self.frames = {}
        for F in (MainMenu, ProblemScreen, CYKScreen, PumpingLemmaScreen, CFGGeneratorScreen, NPDAScreen, CFGtoNPDAScreen, NPDAtoFinalStateScreen, NPDAtoEmptyStackScreen):
            frame = F(container, self)
            self.frames[F.__name__] = frame
            frame.grid(row=0, column=0, sticky="nsew")
        self.show_frame("MainMenu")

    def show_frame(self, page_name, problem_id=None):
        frame = self.frames[page_name]
        if hasattr(frame, 'load_problem'):
             frame.load_problem(problem_id)
        frame.tkraise()

class MainMenu(tk.Frame):
    """The main menu screen."""
    def __init__(self, parent, controller):
        super().__init__(parent, bg=controller.colors["bg_dark"])
        self.controller = controller
        tk.Label(self, text="Theoretical Computer Science Assistant", font=controller.fonts["title"], bg=controller.colors["bg_dark"], fg=controller.colors["text_light"]).pack(pady=(60, 40))
        button_grid = tk.Frame(self, bg=controller.colors["bg_dark"])
        button_grid.pack(expand=True)
        problems = [
            
            {"id": "cyk_algorithm", "title": "CYK Algorithm", "icon": "CYK", "screen": "CYKScreen"},
            {"id": "pumping_lemma", "title": "Pumping Lemma Decomposer", "icon": "uvwxy", "screen": "PumpingLemmaScreen"},
            {"id": "cfg_generator", "title": "CFG Generator", "icon": "G", "screen": "CFGGeneratorScreen"},
            {"id": "npda_generator", "title": "NPDA Generator", "icon": "PDA", "screen": "NPDAScreen"},
            {"id": "cfg_to_npda", "title": "CFG to NPDA Converter", "icon": "G→PDA", "screen": "CFGtoNPDAScreen"},
            {"id": "npda_to_final", "title": "NPDA to Final State", "icon": "PDA→F", "screen": "NPDAtoFinalStateScreen"},
            {"id": "npda_to_empty", "title": "NPDA to Empty Stack", "icon": "PDA→ε", "screen": "NPDAtoEmptyStackScreen"},
        ]
        num_cols = 4
        for i, p in enumerate(problems):
            self.create_menu_button(button_grid, p["id"], p["title"], p["icon"], p["screen"], *divmod(i, num_cols))

    def create_menu_button(self, parent, problem_id, title, icon, screen_name, row, col):
        frame = tk.Frame(parent, bg=self.controller.colors["bg_dark"])
        frame.grid(row=row, column=col, padx=30, pady=25)
        tk.Label(frame, text=icon, font=("Helvetica", 48, "bold"), bg=self.controller.colors["bg_dark"], fg=self.controller.colors["accent_primary"]).pack(pady=(0, 10))
        tk.Label(frame, text=title, font=self.controller.fonts["button"], bg=self.controller.colors["bg_dark"], fg=self.controller.colors["text_light"]).pack()
        for widget in frame.winfo_children():
            widget.bind("<Button-1>", lambda e, s=screen_name, pid=problem_id: self.controller.show_frame(s, pid))
            widget.bind("<Enter>", lambda e, f=frame: self.on_hover(f, True))
            widget.bind("<Leave>", lambda e, f=frame: self.on_hover(f, False))

    def on_hover(self, frame, is_hovering):
        color = self.controller.colors["accent_hover"] if is_hovering else self.controller.colors["accent_primary"]
        frame.config(cursor="hand2" if is_hovering else "")
        frame.winfo_children()[0].config(fg=color)

class LanguageAnalyzer:
    """Analyzes a language string using multiple heuristics."""
    def __init__(self, lang_str):
        self.raw_str = lang_str.strip()
        self.lang_str = self.raw_str 
        self.condition = None
        self.terms = []
        self.variables = set()

    def run(self):
        if '#' in self.raw_str and (' in ' in self.raw_str or '∈' in self.raw_str):
            return self._analyze_property_based()
        return self._analyze_exponent_based()

    def _analyze_property_based(self):
        symbols = sorted(list(set(re.findall(r'#([a-z])\(w\)', self.raw_str))))
        num_symbols = len(symbols)
        sum_match = re.search(r'#([a-z])\(w\)\s*=\s*#([a-z])\(w\)\s*\+\s*#([a-z])\(w\)', self.raw_str)
        if sum_match:
            a, b, c = sum_match.groups()
            return {'cfl': True, 'reason': f"Comparing one count against a sum of two others can be handled by a PDA.", 'proof_type': 'equal_counts_sum', 'details': {'symbols': [a,b,c]}}

        if num_symbols <= 1: return {'cfl': True, 'reason': f"Constraints on {num_symbols} symbol count is regular.", 'proof_type': 'regular', 'details': {'symbols': symbols}}
        elif num_symbols == 2: return {'cfl': True, 'reason': f"Comparing counts of 2 symbols can be handled by a PDA.", 'proof_type': 'equal_counts', 'details': {'symbols': symbols}}
        else: return {'cfl': False, 'reason': f"Comparing counts of {num_symbols} symbols requires more than one stack.", 'proof_type': 'equal_counts', 'details': {'symbols': symbols}}

    def _analyze_exponent_based(self):
        self.lang_str, self.condition = self._split_lang_and_condition(self.raw_str)
        s = self.lang_str
        
        if re.match(r'^[a-z()|*+ ]+$', s, re.I) and any(c in s for c in '*+'):
            return {'cfl': True, 'reason': 'Language is a regular expression.', 'proof_type': 'regular'}
        
        if s == 'ww':
            return {'cfl': False, 'reason': '`ww` duplication is a classic non-CFL.', 'proof_type': 'duplication'}
        
        # --- CORRECTED LOGIC FOR PRIME NUMBER LANGUAGES ---
        if self.condition and "prime" in self.condition.lower():
            # Match pattern like a^n, a^p, etc.
            match = re.match(r'([a-z])\^([a-zA-Z0-9]+)', s)
            if match and match.group(2) in self.condition:
                return {'cfl': False, 'reason': 'Prime number lengths are not context-free.', 'proof_type': 'prime', 'details': {'symbol': match.group(1)}}
        # --- END OF FIX ---
        
        if re.match(r'([a-z])\^\(2\^[a-z]\)', s):
            return {'cfl': False, 'reason': 'Exponential length requirements are not context-free.', 'proof_type': 'exponential', 'details': {'symbol': s[0]}}
        
        try:
            self._parse_terms()
            groups = self._get_dependency_groups()
            for group_indices in groups:
                group_terms = [self.terms[j] for j in group_indices]
                group_vars = sorted(list(set.union(*(set(t['coeffs']) for t in group_terms))))
                if not group_vars: continue
                k_group, mat = len(group_terms), [[term['coeffs'].get(var, 0) for var in group_vars] for term in group_terms]
                rank = int(np.linalg.matrix_rank(np.array(mat))) if NUMPY_AVAILABLE else self._compute_rank_integer(mat)
                if k_group > rank + 1:
                    reason = f"A dependency group with k={k_group} and rank={rank} fails the k > rank + 1 test."
                    return {'cfl': False, 'reason': reason, 'proof_type': 'equal_powers', 'details': {'symbols': [t['symbol'] for t in group_terms]}}
            return {'cfl': True, 'reason': "All dependency groups are context-free.", 'proof_type': 'is_cfl'}
        except ValueError as e:
            return {'cfl': 'Unknown', 'reason': f"Could not analyze the language structure: {e}", 'proof_type': 'unknown'}

    def _split_lang_and_condition(self, text):
        if '|' in text:
            parts = text.split('|', 1)
            return parts[0].strip(), parts[1].strip()
        return text.strip(), None

    def _parse_terms(self):
        tokens = re.findall(r'([a-zA-Z])\s*\^\s*({[^}]+}|[^\s]+)', self.lang_str)
        if not tokens: raise ValueError("No 'symbol^exponent' terms found.")
        self.terms = [] 
        for sym, exp in tokens:
            exp_str = exp.strip().strip('{}')
            coeffs, const = self._analyze_exponent(exp_str)
            self.terms.append({'symbol': sym, 'coeffs': coeffs, 'const': const, 'raw_exp': exp_str})
            for var in coeffs: self.variables.add(var)

    def _analyze_exponent(self, expr_str):
        try:
            tree = ast.parse(expr_str, mode='eval').body
        except SyntaxError:
            raise ValueError(f"Invalid exponent syntax: '{expr_str}'")
        
        coeffs, const = defaultdict(int), 0
        def visit(node, sign=1):
            nonlocal coeffs, const
            if isinstance(node, ast.Constant) and isinstance(node.value, int):
                const += sign * node.value
            elif isinstance(node, ast.Name):
                coeffs[node.id] += sign
            elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
                visit(node.operand, -sign)
            elif isinstance(node, ast.BinOp):
                if isinstance(node.op, ast.Add):
                    visit(node.left, sign)
                    visit(node.right, sign)
                elif isinstance(node.op, ast.Sub):
                    visit(node.left, sign)
                    visit(node.right, -sign)
                elif isinstance(node.op, ast.Mult) and isinstance(node.left, ast.Constant) and isinstance(node.right, ast.Name):
                    coeffs[node.right.id] += sign * node.left.value
                elif isinstance(node.op, ast.Mult) and isinstance(node.left, ast.Name) and isinstance(node.right, ast.Constant):
                    coeffs[node.left.id] += sign * node.right.value
                else:
                    raise ValueError(f"Non-linear exponent: '{expr_str}'")
            else:
                raise ValueError(f"Unsupported exponent expression: '{expr_str}'")
        
        visit(tree)
        return dict(coeffs), const

    def _get_dependency_groups(self):
        n_terms = len(self.terms)
        term_vars = [set(t['coeffs'].keys()) for t in self.terms]
        adj, visited, groups = defaultdict(list), [False] * n_terms, []
        for i in range(n_terms):
            for j in range(i + 1, n_terms):
                if term_vars[i] & term_vars[j]:
                    adj[i].append(j)
                    adj[j].append(i)
        
        for i in range(n_terms):
            if not visited[i]:
                group, stack = [], [i]
                visited[i] = True
                while stack:
                    u = stack.pop()
                    group.append(u)
                    for v in adj[u]:
                        if not visited[v]:
                            visited[v] = True
                            stack.append(v)
                groups.append(sorted(group))
        return groups

    def _compute_rank_integer(self, mat):
        if not mat or not mat[0]: return 0
        m, n = len(mat), len(mat[0])
        M = [[Fraction(x) for x in row] for row in mat]
        rank, row = 0, 0
        for col in range(n):
            if row == m: break
            pivot = next((r for r in range(row, m) if M[r][col] != 0), None)
            if pivot is None: continue
            M[row], M[pivot] = M[pivot], M[row]
            piv_val = M[row][col]
            M[row] = [v / piv_val for v in M[row]]
            for r in range(m):
                if r != row:
                    factor = M[r][col]
                    M[r] = [M[r][c] - factor * M[row][c] for c in range(n)]
            row += 1
            rank += 1
        return rank

class ProblemScreen(tk.Frame):
    """The screen for displaying the language analyzer."""
    def __init__(self, parent, controller):
        super().__init__(parent, bg=controller.colors["bg_content"])
        self.controller = controller
        header = tk.Frame(self, bg="white", padx=20, pady=10); header.pack(fill="x", side="top")
        StyledButton(header, text="← Back to Menu", width=180, height=40, command=lambda: controller.show_frame("MainMenu"), bg=controller.colors["accent_secondary"], fg="white", hover_color=controller.colors["accent_secondary_hover"], font=controller.fonts["body"]).pack(side="left")
        self.content_container = tk.Frame(self, bg=self.cget("bg")); self.content_container.pack(fill="both", expand=True, side="bottom")

    def load_problem(self, problem_id):
        for widget in self.content_container.winfo_children(): widget.destroy()
        if problem_id == "analyzer": self._create_analyzer_content(self.content_container)
        else: tk.Label(self.content_container, text=f"Content for {problem_id} (Not Implemented)", font=self.controller.fonts["h1"], bg=self.cget("bg")).pack(pady=50)

    def _create_analyzer_content(self, parent):
        add_text(parent, "Language Property Analyzer", self.controller, "h1")
        add_text(parent, "Enter a language description. The tool will analyze its structure to determine if it is likely Context-Free.", self.controller, "body")
        card = tk.Frame(parent, bg="white", padx=25, pady=25, relief="solid", bd=1, highlightbackground="#EAECEE", highlightthickness=1); card.pack(pady=20, padx=40, fill="x")
        input_frame = tk.Frame(card, bg=card.cget("bg")); input_frame.pack(fill='x')
        tk.Label(input_frame, text="L = {", font=self.controller.fonts['h2'], bg=card.cget("bg"), fg=self.controller.colors['text_dark']).pack(side='left')
        self.lang_entry = tk.Entry(input_frame, font=self.controller.fonts['code'], width=45, relief='solid', bd=1, highlightthickness=1); self.lang_entry.insert(0, "a^n | n is prime"); self.lang_entry.pack(side='left', padx=5, ipady=5); self.lang_entry.config(highlightbackground="#bdc3c7", highlightcolor=self.controller.colors['accent_primary'])
        tk.Label(input_frame, text="}", font=self.controller.fonts['h2'], bg=card.cget("bg"), fg=self.controller.colors['text_dark']).pack(side='left')
        help_icon = tk.Label(input_frame, text="?", font=("Helvetica", 12, "bold"), bg="#bdc3c7", fg="white", relief="flat", padx=5, pady=2); help_icon.pack(side="left", padx=(10,15))
        tooltip_text = "Enter a language description for the analyzer.\n\n1. Property-Based (Equal Counts)\n   - w in {a,b}* | #a(w)=#b(w)\n\n2. Exponent-Based (Fixed Structure)\n   - a^n b^n c^n\n\n3. Special Non-CFL Patterns\n   - ww, a^p | p is prime, a^(2^n)\n\n4. Regular Expressions\n   - (a+b)*, a*b*"
        HelpTooltip(help_icon, text=tooltip_text)
        StyledButton(input_frame, text="Analyze Language", command=self._run_analysis, bg=self.controller.colors['accent_primary'], fg='white', hover_color=self.controller.colors['accent_hover'], font=self.controller.fonts['button']).pack(side='left', padx=10)
        self.results_text = tk.Text(parent, font=self.controller.fonts['body'], bg='white', relief='solid', borderwidth=1, wrap='word', state='disabled', padx=30, pady=20, spacing1=5, spacing3=15); self.results_text.pack(fill='both', expand=True, pady=(0, 20), padx=40)
        self.configure_text_tags(self.results_text)
        
    def configure_text_tags(self, widget):
        for tag, font in self.controller.fonts.items(): widget.tag_configure(tag, font=font)
        widget.tag_configure("h1", foreground=self.controller.colors['text_dark'], spacing3=15); widget.tag_configure("h2", foreground=self.controller.colors['text_dark'], spacing3=10); widget.tag_configure("body", foreground=self.controller.colors['text_dark']); widget.tag_configure("code", background=self.controller.colors['code_bg'], lmargin1=20, lmargin2=20, rmargin=20)
        widget.tag_configure("conclusion_success", font=self.controller.fonts['h2'], foreground=self.controller.colors['conclusion_text_success']); widget.tag_configure("conclusion_failure", font=self.controller.fonts['h2'], foreground=self.controller.colors['conclusion_text_fail'])
    
    def add_proof_step(self, widget, tag, text): widget.insert('end', text, tag)

    def _run_analysis(self):
        lang_str = self.lang_entry.get(); self.results_text.config(state='normal', bg="white"); self.results_text.delete('1.0', tk.END)
        try:
            analyzer = LanguageAnalyzer(lang_str); result = analyzer.run(); is_cfl = result['cfl']
            bg_color = self.controller.colors['bg_content']
            if is_cfl is True: bg_color = self.controller.colors['success_bg']
            elif is_cfl is False: bg_color = self.controller.colors['failure_bg']
            self.results_text.config(bg=bg_color)

            verdict_text = "Likely Context-Free" if is_cfl else "Likely NOT Context-Free" if is_cfl is False else "Analysis Unknown"
            self.add_proof_step(self.results_text, "h1", f"Analysis Result: {verdict_text}\n\n"); self.add_proof_step(self.results_text, "body", result.get('reason', '') + '\n\n')
            proof_type = result.get('proof_type')
            if proof_type:
                generator_func = getattr(self, f"generate_{proof_type}_proof", None)
                if generator_func: generator_func(self.results_text, result)
        except Exception as e: messagebox.showerror("Analysis Error", str(e))
        finally: self.results_text.config(state='disabled')

    def generate_regular_proof(self, widget, result): self.add_proof_step(widget, "h2", "Grammar Sketch\n"); self.add_proof_step(widget, "body", "Regular languages can be described by right-linear grammars.\n")
    def generate_is_cfl_proof(self, widget, result): self.add_proof_step(widget, "h2", "Grammar/PDA Sketch\n"); self.add_proof_step(widget, "body", "A grammar or PDA can be constructed to recognize this language.\n")
    def generate_pumping_lemma_sketch(self, widget, reason, s_choice="s"):
        self.add_proof_step(widget, "h2", "Formal Proof Sketch\n"); self.add_proof_step(widget, "body", "A formal proof uses the Pumping Lemma for CFLs.\n"); self.add_proof_step(widget, "body", f"1. Choose a strategic string, e.g., s = {s_choice}.\n"); self.add_proof_step(widget, "body", f"2. Show that pumping s produces a string not in the language because {reason}.\n"); self.add_proof_step(widget, "body", "This leads to a contradiction, proving the language is not context-free.\n")
    def generate_duplication_proof(self, widget, result): self.generate_pumping_lemma_sketch(widget, "it breaks the ww structure", "aᵖbᵖaᵖbᵖ")
    def generate_prime_proof(self, widget, result): self.generate_pumping_lemma_sketch(widget, "the length can be pumped to be composite", f"{result['details']['symbol']}ᵖ (p is a large prime)")
    def generate_exponential_proof(self, widget, result): self.generate_pumping_lemma_sketch(widget, "the length will fall between two powers of 2", f"{result['details']['symbol']}^(2ᵖ)")
    def generate_equal_powers_proof(self, widget, result): s_str_p = "".join([f"{sym}^p" for sym in result['details']['symbols']]); self.generate_pumping_lemma_sketch(widget, "it breaks symbol count equality", s_str_p)
    def generate_equal_counts_proof(self, widget, result): self.add_proof_step(widget, "h2", "Theoretical Reason\n"); self.add_proof_step(widget, "body", "This language is a classic non-CFL. Proving it formally requires showing that a PDA cannot maintain multiple simultaneous counts. The intersection with a regular language like a*b*c* reduces the problem to aⁿbⁿcⁿ, which can be disproven with the Pumping Lemma.\n")

class CYKScreen(tk.Frame):
    """The screen for parsing words with the CYK Algorithm, now with auto-CNF conversion."""
    def __init__(self, parent, controller):
        super().__init__(parent, bg=controller.colors["bg_content"])
        self.controller = controller
        header = tk.Frame(self, bg="white", padx=20, pady=10); header.pack(fill="x", side="top", pady=(0,1))
        StyledButton(header, text="← Back to Menu", width=180, height=40, command=lambda: controller.show_frame("MainMenu"), bg=controller.colors["accent_secondary"], fg="white", hover_color=controller.colors["accent_secondary_hover"], font=controller.fonts["body"]).pack(side="left")
        self.main_canvas = tk.Canvas(self, bg=controller.colors["bg_content"], highlightthickness=0); scrollbar = tk.Scrollbar(self, orient="vertical", command=self.main_canvas.yview)
        self.scrollable_frame = tk.Frame(self.main_canvas, bg=controller.colors["bg_content"]); self.scrollable_frame.bind("<Configure>", lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all")))
        self.bind_all("<MouseWheel>", self._on_mousewheel); self.main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw"); self.main_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y"); self.main_canvas.pack(side="left", fill="both", expand=True); self._create_cyk_content(self.scrollable_frame)

    def _on_mousewheel(self, event):
        if event.delta: self.main_canvas.yview_scroll(-1 * (event.delta // 120), "units")
        else:
            if event.num == 5: self.main_canvas.yview_scroll(1, "units")
            elif event.num == 4: self.main_canvas.yview_scroll(-1, "units")

    def _create_cyk_content(self, parent):
        add_text(parent, "CYK Algorithm Parser", self.controller, "h1")
        add_text(parent, "Enter a grammar and a word. If the grammar is not in CNF, check the box to convert it automatically.", self.controller, "body")
        input_frame = tk.Frame(parent, bg="white", padx=25, pady=25); input_frame.pack(pady=20, padx=40, fill="x")
        dark_fg = self.controller.colors["text_dark"]
        tk.Label(input_frame, text="Grammar (any CFG)", font=self.controller.fonts['h2'], bg="white", fg=dark_fg).grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 10))
        tk.Label(input_frame, text="Non-Terminals (V):", bg="white", fg=dark_fg).grid(row=1, column=0, sticky='w')
        self.v_entry = tk.Entry(input_frame, font=self.controller.fonts['code']); self.v_entry.grid(row=1, column=1, sticky='ew', padx=5, pady=2); self.v_entry.insert(0, "S, Z, X, Y, A, B")
        tk.Label(input_frame, text="Terminals (Σ):", bg="white", fg=dark_fg).grid(row=2, column=0, sticky='w')
        self.sigma_entry = tk.Entry(input_frame, font=self.controller.fonts['code']); self.sigma_entry.grid(row=2, column=1, sticky='ew', padx=5, pady=2); self.sigma_entry.insert(0, "a, b, c")
        tk.Label(input_frame, text="Start Symbol (S):", bg="white", fg=dark_fg).grid(row=3, column=0, sticky='w')
        self.s_entry = tk.Entry(input_frame, font=self.controller.fonts['code'], width=5); self.s_entry.grid(row=3, column=1, sticky='w', padx=5, pady=2); self.s_entry.insert(0, "S")
        tk.Label(input_frame, text="Productions (P):", bg="white", fg=dark_fg).grid(row=4, column=0, sticky='nw')
        self.p_text = tk.Text(input_frame, font=self.controller.fonts['code'], height=6, width=40); self.p_text.grid(row=4, column=1, sticky='ew', padx=5, pady=2); self.p_text.insert("1.0", "S -> ε | c | ZZ | XY | YX\nZ -> c | ZZ | XY | YX\nX -> a | AZ\nY -> b | BZ\nA -> a\nB -> b")
        
        self.convert_cnf_var = tk.IntVar(value=1)
        tk.Checkbutton(input_frame, text="Convert to CNF automatically", variable=self.convert_cnf_var, bg="white", activebackground="white", fg=dark_fg).grid(row=5, column=1, sticky='w', pady=5)
        
        tk.Label(input_frame, text="Word (w):", font=self.controller.fonts['h2'], bg="white", fg=dark_fg).grid(row=6, column=0, sticky='w', pady=(20, 10))
        self.w_entry = tk.Entry(input_frame, font=self.controller.fonts['code']); self.w_entry.grid(row=6, column=1, sticky='ew', padx=5, pady=2); self.w_entry.insert(0, "aacbc")
        input_frame.grid_columnconfigure(1, weight=1)
        StyledButton(input_frame, text="Run CYK", command=self._run_cyk, bg=self.controller.colors['accent_primary'], fg='white', hover_color=self.controller.colors['accent_hover'], font=self.controller.fonts['button']).grid(row=7, column=1, pady=20, sticky='e')
        self.results_frame = tk.Frame(parent, bg=self.cget("bg"), padx=40); self.results_frame.pack(fill='both', expand=True, pady=(0,20))

    def _parse_general_grammar(self):
        V = {v.strip() for v in self.v_entry.get().split(',')}
        Sigma = {t.strip() for t in self.sigma_entry.get().split(',')}
        S = self.s_entry.get().strip()
        P = defaultdict(list)
        for line in self.p_text.get("1.0", "end").strip().split('\n'):
            if '->' not in line: continue
            lhs, rhs_part = line.split('->')
            lhs = lhs.strip()
            for rhs in rhs_part.split('|'):
                processed_rhs = rhs.strip()
                # Split RHS into list of symbols by finding all non-terminals or terminals
                symbols = re.findall(f"({'|'.join(sorted(list(V | Sigma), key=len, reverse=True))})", processed_rhs)
                P[lhs].append(symbols if processed_rhs != 'ε' else [])
        return V, Sigma, P, S

    def _parse_cnf_grammar_for_cyk(self, cnf_p, cnf_s):
        start_symbol = cnf_s
        productions_rev = defaultdict(list)
        for lhs, rhss in cnf_p.items():
            for rhs in rhss:
                productions_rev[rhs].append(lhs)
        return {"S": start_symbol, "P_rev": dict(productions_rev)}

    def _run_cyk(self):
        for widget in self.results_frame.winfo_children(): widget.destroy()
        try:
            V, Sigma, P, S = self._parse_general_grammar()
            
            # --- NEW LOGIC: Conditional Conversion ---
            if self.convert_cnf_var.get():
                converter = CNFConverter(V, Sigma, P, S)
                cnf_grammar = converter.convert()
                
                # Display the converted grammar
                tk.Label(self.results_frame, text="Converted CNF Grammar:", font=self.controller.fonts['h2'], bg=self.cget("bg"), fg=self.controller.colors['text_dark']).pack(anchor='w', pady=(10,5))
                cnf_text = tk.Text(self.results_frame, font=self.controller.fonts['code'], height=10, wrap='word', bg=self.controller.colors['code_bg'])
                cnf_text.pack(fill='x', expand=True, pady=(0, 20))
                cnf_text.insert('end', f"V' = {{ {', '.join(sorted(list(cnf_grammar['V'])))} }}\n")
                cnf_text.insert('end', f"S' = {cnf_grammar['S']}\n\nProductions P':\n")
                for lhs, rhss in sorted(cnf_grammar['P'].items()):
                    cnf_text.insert('end', f"  {lhs} -> {' | '.join(rhss)}\n")
                cnf_text.config(state='disabled')
            else:
                # Assume grammar is already in CNF
                cnf_grammar = {"V": V, "Sigma": Sigma, "P": {k: ["".join(p) for p in v] for k, v in P.items()}, "S": S}

            # --- END NEW LOGIC ---

            grammar_for_cyk = self._parse_cnf_grammar_for_cyk(cnf_grammar['P'], cnf_grammar['S'])
            word = self.w_entry.get().strip()
            if not word: word = "ε"
            
            n = len(word)
            table = [[set() for _ in range(n)] for _ in range(n)]

            # CYK Step 1: Fill diagonal
            for i in range(n):
                terminal = word[i]
                if terminal in grammar_for_cyk['P_rev']:
                    for var in grammar_for_cyk['P_rev'][terminal]:
                        table[i][i].add(var)
            
            # CYK Step 2: Fill rest of table
            for length in range(2, n + 1):
                for i in range(n - length + 1):
                    j = i + length - 1
                    for k in range(i, j):
                        b_prods, c_prods = table[i][k], table[k+1][j]
                        if not b_prods or not c_prods: continue
                        for B in b_prods:
                            for C in c_prods:
                                rhs = f"{B}{C}"
                                if rhs in grammar_for_cyk['P_rev']:
                                    for A in grammar_for_cyk['P_rev'][rhs]:
                                        table[i][j].add(A)
            
            final_nonterminals = table[0][n-1] if n > 0 else set()
            if n == 0 and 'ε' in grammar_for_cyk['P_rev'] and grammar_for_cyk['S'] in grammar_for_cyk['P_rev']['ε']:
                 final_nonterminals.add(grammar_for_cyk['S'])

            self.display_cyk_results(grammar_for_cyk, word, table, final_nonterminals)

        except Exception as e:
            messagebox.showerror("Algorithm Error", f"An error occurred: {e}\n\nThis may be due to an invalid grammar format.")
            raise e

    def display_cyk_results(self, grammar, word, table, final_nonterminals):
        dark_fg = self.controller.colors["text_dark"]
        tk.Label(self.results_frame, text="CYK Table:", font=self.controller.fonts['h2'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(20,5))
        table_frame = tk.Frame(self.results_frame, bg="white"); table_frame.pack(pady=5, anchor='w')
        n = len(word)
        if n > 0:
            for i in range(n):
                for j in range(n):
                    if j >= i:
                        cell_content = '{' + ','.join(sorted(list(table[i][j]))) + '}' if table[i][j] else '{}'
                        tk.Label(table_frame, text=cell_content, relief='solid', borderwidth=1, width=10, height=2, font=self.controller.fonts['code']).grid(row=i, column=j)
        
        tk.Label(self.results_frame, text="Result:", font=self.controller.fonts['h2'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(20, 5))
        is_in_language = grammar['S'] in final_nonterminals
        verdict_text = f"Therefore, the word w = '{word}' IS in L(G)." if is_in_language else f"Therefore, the word w = '{word}' IS NOT in L(G)."
        verdict_color = self.controller.colors['conclusion_text_success'] if is_in_language else self.controller.colors['conclusion_text_fail']
        tk.Label(self.results_frame, text=verdict_text, font=self.controller.fonts['h2'], fg=verdict_color, bg=self.cget("bg")).pack(anchor='w', pady=10)

class PumpingLemmaScreen(tk.Frame):
    """
    The screen for finding and decomposing a pumpable string from a CFG.
    This is the final, corrected version.
    """
    def __init__(self, parent, controller):
        super().__init__(parent, bg=controller.colors["bg_content"])
        self.controller = controller
        
        header = tk.Frame(self, bg="white", padx=20, pady=10)
        header.pack(fill="x", side="top", pady=(0,1))
        StyledButton(header, text="← Back to Menu", width=180, height=40, command=lambda: controller.show_frame("MainMenu"), bg=controller.colors["accent_secondary"], fg="white", hover_color=controller.colors["accent_secondary_hover"], font=controller.fonts["body"]).pack(side="left")

        self.main_canvas = tk.Canvas(self, bg=controller.colors["bg_content"], highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient="vertical", command=self.main_canvas.yview)
        self.scrollable_frame = tk.Frame(self.main_canvas, bg=controller.colors["bg_content"])
        self.scrollable_frame.bind("<Configure>", lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all")))
        self.bind_all("<MouseWheel>", self._on_mousewheel)
        self.main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.main_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.main_canvas.pack(side="left", fill="both", expand=True)

        self._create_pumping_lemma_content(self.scrollable_frame)

    def _on_mousewheel(self, event):
        if event.delta: self.main_canvas.yview_scroll(-1 * (event.delta // 120), "units")
        else:
            if event.num == 5: self.main_canvas.yview_scroll(1, "units")
            elif event.num == 4: self.main_canvas.yview_scroll(-1, "units")

    def _create_pumping_lemma_content(self, parent):
        add_text(parent, "Pumping Lemma Decomposer", self.controller, "h1")
        add_text(parent, "Enter a CFG to find a pumpable string and its uvwxy decomposition.", self.controller, "body")

        input_frame = tk.Frame(parent, bg="white", padx=25, pady=25)
        input_frame.pack(pady=20, padx=40, fill="x")
        dark_fg = self.controller.colors["text_dark"]
        
        tk.Label(input_frame, text="Grammar (CFG)", font=self.controller.fonts['h2'], bg="white", fg=dark_fg).grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 10))
        tk.Label(input_frame, text="Non-Terminals (V):", bg="white", fg=dark_fg).grid(row=1, column=0, sticky='w')
        self.pl_v_entry = tk.Entry(input_frame, font=self.controller.fonts['code']); self.pl_v_entry.grid(row=1, column=1, sticky='ew', padx=5, pady=2); self.pl_v_entry.insert(0, "S, X, Y")
        tk.Label(input_frame, text="Terminals (Σ):", bg="white", fg=dark_fg).grid(row=2, column=0, sticky='w')
        self.pl_sigma_entry = tk.Entry(input_frame, font=self.controller.fonts['code']); self.pl_sigma_entry.grid(row=2, column=1, sticky='ew', padx=5, pady=2); self.pl_sigma_entry.insert(0, "a, b, c")
        tk.Label(input_frame, text="Start Symbol (S):", bg="white", fg=dark_fg).grid(row=3, column=0, sticky='w')
        self.pl_s_entry = tk.Entry(input_frame, font=self.controller.fonts['code'], width=5); self.pl_s_entry.grid(row=3, column=1, sticky='w', padx=5, pady=2); self.pl_s_entry.insert(0, "S")
        tk.Label(input_frame, text="Productions (P):", bg="white", fg=dark_fg).grid(row=4, column=0, sticky='nw')
        self.pl_p_text = tk.Text(input_frame, font=self.controller.fonts['code'], height=4, width=40); self.pl_p_text.grid(row=4, column=1, sticky='ew', padx=5, pady=2); self.pl_p_text.insert("1.0", "S -> bXbc | SaS\nX -> aY | YY | ba\nY -> ε | Xab")
        
        input_frame.grid_columnconfigure(1, weight=1)
        StyledButton(input_frame, text="Find Pumpable String", command=self._run_pumping_lemma_finder, bg=self.controller.colors['accent_primary'], fg='white', hover_color=self.controller.colors['accent_hover'], font=self.controller.fonts['button']).grid(row=5, column=1, pady=20, sticky='e')
        
        self.pl_results_frame = tk.Frame(parent, bg=self.cget("bg"), padx=40)
        self.pl_results_frame.pack(fill='both', expand=True, pady=(0,20))

    def _parse_pl_grammar(self):
        non_terminals = {v.strip() for v in self.pl_v_entry.get().split(',')}
        terminals = {t.strip() for t in self.pl_sigma_entry.get().split(',')}
        start_symbol = self.pl_s_entry.get().strip()
        productions = defaultdict(list)
        for line in self.pl_p_text.get("1.0", "end").strip().split('\n'):
            if '->' not in line: continue
            lhs, rhs_part = line.split('->')
            lhs = lhs.strip()
            for rhs in rhs_part.split('|'):
                processed_rhs = rhs.strip()
                productions[lhs].append([] if processed_rhs == 'ε' else list(processed_rhs))
        return {"V": non_terminals, "Sigma": terminals, "S": start_symbol, "P": dict(productions)}

    def _run_pumping_lemma_finder(self):
        for widget in self.pl_results_frame.winfo_children(): widget.destroy()
        try:
            self.grammar_info = self._parse_pl_grammar()
            decomposition = self._find_decomposition()
            
            if decomposition:
                tree = self._build_tree_from_decomp(decomposition)
                self.display_pumping_results(decomposition, tree)
            else:
                messagebox.showinfo("Not Found", "No pumpable derivation could be found within the search limit. The language might be finite or the grammar too complex.")
        except Exception as e:
            messagebox.showerror("Error", f"An error occurred: {e}")

    def _find_decomposition(self, max_deriv_len=7):
        # 1. Find a recursive variable 'A' by searching for derivations A =>* ...A...
        for A in self.grammar_info['V']:
            # Use BFS to explore derivations from A
            # State in queue: (current_sentential_form)
            q = [([A])]  
            visited = {"".join(A)}
            
            while q:
                s_form = q.pop(0)
                if len(s_form) > max_deriv_len: continue

                # Check if we found a recursive derivation A =>* ... A ...
                if A in s_form and s_form != [A]:
                    # We found one! Now extract v and x
                    first_A_idx = s_form.index(A)
                    v = [s for s in s_form[:first_A_idx] if s in self.grammar_info['Sigma']]
                    x = [s for s in s_form[first_A_idx+1:] if s in self.grammar_info['Sigma']]

                    if not v and not x: continue # This is a useless pump A => A

                    # 3. Find a terminating derivation A =>* w
                    w_deriv = self._get_terminating_string(A)
                    if w_deriv is None: continue 

                    # 4. Find a path from S to uAy
                    s_deriv, _ = self._find_derivation_path(self.grammar_info["S"], A)
                    u, y = [], []
                    if s_deriv:
                        a_idx = s_deriv.index(A)
                        u = [s for s in s_deriv[:a_idx] if s in self.grammar_info["Sigma"]]
                        y = [s for s in s_deriv[a_idx+1:] if s in self.grammar_info["Sigma"]]

                    return {
                        'u': "".join(u), 'v': "".join(v), 'w': "".join(w_deriv), 'x': "".join(x), 'y': "".join(y),
                        'A': A, 's_deriv': s_deriv, 'rec_deriv': s_form, 'term_deriv': w_deriv
                    }
                
                # Expand the first non-terminal in the current form
                expanded = False
                for i, sym in enumerate(s_form):
                    if sym in self.grammar_info['V']:
                        for p_rule in self.grammar_info['P'].get(sym, []):
                            new_s_form = s_form[:i] + p_rule + s_form[i+1:]
                            if "".join(new_s_form) not in visited:
                                visited.add("".join(new_s_form))
                                q.append((new_s_form))
                        expanded = True
                        break 
        return None

    def _get_terminating_string(self, start_sym, max_len=5):
        q = [([start_sym])]
        visited = {"".join(start_sym)}
        while q:
            s_form = q.pop(0)
            if len(s_form) > max_len: continue
            if all(s in self.grammar_info['Sigma'] for s in s_form):
                return s_form # Found a terminal string
            
            expanded = False
            for i, sym in enumerate(s_form):
                if sym in self.grammar_info['V']:
                    # Prioritize non-recursive rules for faster termination
                    rules = sorted(self.grammar_info['P'].get(sym,[]), key=lambda p: sym not in p, reverse=True)
                    for p_rule in rules:
                        new_s_form = s_form[:i] + p_rule + s_form[i+1:]
                        if "".join(new_s_form) not in visited:
                            visited.add("".join(new_s_form))
                            q.append(new_s_form)
                    expanded = True
                    break
        return None


    def _find_derivation_path(self, start_sym, end_sym, max_len=5):
        q = [([start_sym])]
        visited = {start_sym}
        while q:
            s_form = q.pop(0)
            if len(s_form) > max_len: continue
            if end_sym in s_form: return s_form, True
            
            for i, sym in enumerate(s_form):
                if sym in self.grammar_info["V"]:
                    for p_rule in self.grammar_info["P"].get(sym, []):
                        new_s_form = s_form[:i] + p_rule + s_form[i+1:]
                        if "".join(new_s_form) not in visited:
                            visited.add("".join(new_s_form))
                            q.append(new_s_form)
        return None, False

    def _build_tree_from_decomp(self, decomp):
        A = decomp['A']
        
        def build_from_sentential(form):
            return [{'name': sym, 'children': []} for sym in form]

        # Bottom level: A =>* w
        cycle_node = {'name': A, 'children': build_from_sentential(decomp['term_deriv']), 'is_cycle': True}
        
        # Mid level: A =>* vAx
        pump_parent_children = []
        rec_form = decomp['rec_deriv']
        if A in rec_form:
            a_idx = rec_form.index(A)
            pump_parent_children.extend(build_from_sentential(rec_form[:a_idx]))
            pump_parent_children.append(cycle_node)
            pump_parent_children.extend(build_from_sentential(rec_form[a_idx+1:]))
        else: # Should not happen based on finder logic
             pump_parent_children.append(cycle_node)

        pump_parent_node = {'name': A, 'children': pump_parent_children}
        
        # Top level: S =>* uAy
        if self.grammar_info['S'] == A and not decomp['u'] and not decomp['y']:
            return pump_parent_node

        s_children = []
        if decomp['s_deriv']:
            if A in decomp['s_deriv']:
                s_idx = decomp['s_deriv'].index(A)
                s_children.extend(build_from_sentential(decomp['s_deriv'][:s_idx]))
                s_children.append(pump_parent_node)
                s_children.extend(build_from_sentential(decomp['s_deriv'][s_idx+1:]))
            else:
                 s_children.append(pump_parent_node)
        else:
             s_children.append(pump_parent_node)

        return {'name': self.grammar_info['S'], 'children': s_children}

    def display_pumping_results(self, decomposition, tree):
        dark_fg = self.controller.colors["text_dark"]
        
        tk.Label(self.pl_results_frame, text="Found Pumpable Derivation", font=self.controller.fonts['h2'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        
        tk.Label(self.pl_results_frame, text="Parse Tree:", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        tree_canvas = tk.Canvas(self.pl_results_frame, bg="white", height=350, relief='solid', bd=1)
        tree_canvas.pack(fill='x', expand=True, pady=5)
        tree_canvas.update_idletasks()
        
        self._draw_tree_recursive(tree_canvas, tree, tree_canvas.winfo_width()/2, 40, tree_canvas.winfo_width() * 0.95, 75)
        
        u, v, w, x, y = decomposition['u'], decomposition['v'], decomposition['w'], decomposition['x'], decomposition['y']
        s = u + v + w + x + y

        tk.Label(self.pl_results_frame, text="Decomposition s = uvwxy", font=self.controller.fonts['h2'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(20, 5))
        tk.Label(self.pl_results_frame, text=f"Generated String (s): {s}", font=self.controller.fonts['body'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.pl_results_frame, text=f"u = '{u}'", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.pl_results_frame, text=f"v = '{v}'", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.pl_results_frame, text=f"w = '{w}'", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.pl_results_frame, text=f"x = '{x}'", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.pl_results_frame, text=f"y = '{y}'", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        
        tk.Label(self.pl_results_frame, text="Pumped Language", font=self.controller.fonts['h2'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(20, 5))
        pumped_string = f"{u}({v})ⁱ{w}({x})ⁱ for i ≥ 0" if not y else f"{u}({v})ⁱ{w}({x})ⁱ{y} for i ≥ 0"
        tk.Label(self.pl_results_frame, text=f"The generalized pumped string is: {pumped_string}", font=self.controller.fonts['body'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')

    def _draw_tree_recursive(self, canvas, node, x, y, width, y_offset, parent_coords=None):
        if not node: return

        is_terminal = node['name'] in self.grammar_info["Sigma"]

        node_radius = 18
        node_color = "#1ABC9C" if is_terminal else "#3498DB"
        if node.get('is_cycle'): 
            node_color = "#E74C3C" 

        if parent_coords:
            canvas.create_line(parent_coords[0], parent_coords[1], x, y, width=1.5, fill="#7f8c8d")
        
        canvas.create_oval(x - node_radius, y - node_radius, x + node_radius, y + node_radius, fill=node_color, outline="black", width=2)
        canvas.create_text(x, y, text=node['name'], fill="white", font=("Helvetica", 11, "bold"))

        children = node.get('children', [])
        num_children = len(children)
        if num_children > 0:
            child_width = width / num_children
            start_x = x - (width / 2) + (child_width / 2)
            
            for i, child in enumerate(children):
                child_x = start_x + (i * child_width)
                child_y = y + y_offset
                self._draw_tree_recursive(canvas, child, child_x, child_y, child_width, y_offset, parent_coords=(x, y))

class CFGGeneratorScreen(tk.Frame):
    """The screen for generating a CFG for a given language description."""
    def __init__(self, parent, controller):
        super().__init__(parent, bg=controller.colors["bg_content"])
        self.controller = controller
        
        header = tk.Frame(self, bg="white", padx=20, pady=10)
        header.pack(fill="x", side="top", pady=(0,1))
        StyledButton(header, text="← Back to Menu", width=180, height=40, command=lambda: controller.show_frame("MainMenu"), bg=controller.colors["accent_secondary"], fg="white", hover_color=controller.colors["accent_secondary_hover"], font=controller.fonts["body"]).pack(side="left")

        self.main_canvas = tk.Canvas(self, bg=controller.colors["bg_content"], highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient="vertical", command=self.main_canvas.yview)
        self.scrollable_frame = tk.Frame(self.main_canvas, bg=controller.colors["bg_content"])
        self.scrollable_frame.bind("<Configure>", lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all")))
        self.bind_all("<MouseWheel>", self._on_mousewheel)
        self.main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.main_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.main_canvas.pack(side="left", fill="both", expand=True)

        self._create_cfg_gen_content(self.scrollable_frame)

    def _on_mousewheel(self, event):
        if event.delta: self.main_canvas.yview_scroll(-1 * (event.delta // 120), "units")
        else:
            if event.num == 5: self.main_canvas.yview_scroll(1, "units")
            elif event.num == 4: self.main_canvas.yview_scroll(-1, "units")

    def _create_cfg_gen_content(self, parent):
        add_text(parent, "Context-Free Grammar Generator", self.controller, "h1")
        add_text(parent, "Enter a language description to generate a CFG for it.", self.controller, "body")

        input_frame = tk.Frame(parent, bg="white", padx=25, pady=25)
        input_frame.pack(pady=20, padx=40, fill="x")
        dark_fg = self.controller.colors["text_dark"]
        
        tk.Label(input_frame, text="Language L = {", font=self.controller.fonts['h2'], bg="white", fg=dark_fg).grid(row=0, column=0, sticky='w')
        self.cfg_lang_entry = tk.Entry(input_frame, font=self.controller.fonts['code'], width=50); self.cfg_lang_entry.grid(row=0, column=1, sticky='ew'); self.cfg_lang_entry.insert(0, "a^n b^(n+m) c^m")
        tk.Label(input_frame, text="}", font=self.controller.fonts['h2'], bg="white", fg=dark_fg).grid(row=0, column=2, sticky='w')
        
        help_icon = tk.Label(input_frame, text="?", font=("Helvetica", 12, "bold"), bg="#bdc3c7", fg="white", relief="flat", padx=5, pady=2); help_icon.grid(row=0, column=3, sticky='w', padx=(10,0))
        tooltip_text = "Enter a language description.\n\nExamples:\n- a^n b^n\n- a^n b^(n+m) c^m\n- #a(w) = #b(w)\n- L1 ∪ L2 (use 'U' for union)\n  e.g., a^n b^n U c^m d^m"
        HelpTooltip(help_icon, text=tooltip_text)

        input_frame.grid_columnconfigure(1, weight=1)
        StyledButton(input_frame, text="Generate Grammar", command=self._run_cfg_generator, bg=self.controller.colors['accent_primary'], fg='white', hover_color=self.controller.colors['accent_hover'], font=self.controller.fonts['button']).grid(row=1, column=1, pady=20, sticky='e')
        
        self.cfg_results_frame = tk.Frame(parent, bg=self.cget("bg"), padx=40)
        self.cfg_results_frame.pack(fill='both', expand=True, pady=(0,20))

    def _run_cfg_generator(self):
        for widget in self.cfg_results_frame.winfo_children(): widget.destroy()
        try:
            lang_str = self.cfg_lang_entry.get()
            generator = CFGGenerator(lang_str)
            result = generator.run()
            self.display_cfg_results(result)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def display_cfg_results(self, result):
        dark_fg = self.controller.colors["text_dark"]
        tk.Label(self.cfg_results_frame, text="Generated Grammar", font=self.controller.fonts['h2'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        
        tk.Label(self.cfg_results_frame, text="Method:", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        explanation_text = tk.Text(self.cfg_results_frame, font=self.controller.fonts['body'], height=5, wrap='word', bg=self.controller.colors['code_bg'], relief='solid', bd=1)
        explanation_text.pack(fill='x', expand=True, pady=(0,10))
        explanation_text.insert('end', result['explanation'])
        explanation_text.config(state='disabled')

        tk.Label(self.cfg_results_frame, text="Grammar G = (V, Σ, P, S):", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        tk.Label(self.cfg_results_frame, text=f"V = {{ {', '.join(result['V'])} }}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.cfg_results_frame, text=f"Σ = {{ {', '.join(result['Sigma'])} }}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.cfg_results_frame, text=f"S = {result['S']}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        
        tk.Label(self.cfg_results_frame, text="Productions P:", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        p_text = tk.Text(self.cfg_results_frame, font=self.controller.fonts['code'], height=8, wrap='word', bg=self.controller.colors['code_bg'], relief='solid', bd=1)
        p_text.pack(fill='x', expand=True)
        for line in result['P']:
            p_text.insert('end', line + '\n')
        p_text.config(state='disabled')

class CFGGenerator(LanguageAnalyzer):
    """Generates a CFG for a given language description. This is the new, more powerful version."""
    
    def run(self):
        # 1. Handle Unions
        if 'U' in self.raw_str:
            parts = [p.strip() for p in self.raw_str.split('U')]
            explanation = f"Language is a union of {len(parts)} sub-languages. A new start symbol S' non-deterministically chooses the start symbol of each sub-grammar."
            grammars = []
            for i, part_str in enumerate(parts):
                # Recursively call the generator for each part of the union
                sub_gen = CFGGenerator(part_str)
                # Pass a unique start symbol for each sub-grammar, e.g., S1, S2
                grammars.append(sub_gen._generate_grammar(start_symbol_name=f"S{i+1}"))
            
            # Combine the grammars
            V, Sigma, P, S = set(['S']), set(), [], 'S'
            s_productions = " | ".join([f"S{i+1}" for i in range(len(grammars))])
            P.append(f"S -> {s_productions}")
            for g in grammars:
                V.update(g['V']); Sigma.update(g['Sigma']); P.extend(g['P'])
            return {"V": sorted(list(V)), "Sigma": sorted(list(Sigma)), "P": P, "S": S, "explanation": explanation}

        # 2. Handle single language patterns
        return self._generate_grammar(start_symbol_name='S')

    def _generate_grammar(self, start_symbol_name='S'):
        # First, check for simple property-based languages
        analysis = super().run()
        if analysis['proof_type'] == 'equal_counts':
            s = analysis['details']['symbols']; V, Sigma, P = {start_symbol_name}, set(s), []
            s0, s1 = s[0], s[1]
            P.append(f"{start_symbol_name} -> ε | {s0}{start_symbol_name}{s1} | {s1}{start_symbol_name}{s0} | {start_symbol_name}{start_symbol_name}")
            explanation = "For languages with equal numbers of two symbols (e.g., #a(w)=#b(w)), a standard grammar can be used that balances symbols around a recursive center."
            return {"V": sorted(list(V)), "Sigma": sorted(list(Sigma)), "P": P, "S": start_symbol_name, "explanation": explanation}

        # Main logic for exponent-based languages
        try:
            self._parse_and_unfold_terms()
            decomposed_parts = self._find_concatenation_split()

            if len(decomposed_parts) > 1:
                # Build grammar from concatenation
                explanation = f"The language was decomposed into a concatenation of {len(decomposed_parts)} simpler, independent languages. The final grammar combines the sub-grammars."
                grammars = []
                for i, part_terms in enumerate(decomposed_parts):
                    grammars.append(self._generate_from_terms(part_terms, start_symbol_name=f"S{i+1}"))
                
                V, Sigma, P, S = {start_symbol_name}, set(), [], start_symbol_name
                s_production = "".join([f"S{i+1}" for i in range(len(grammars))])
                P.append(f"{S} -> {s_production}")
                for g in grammars:
                    V.update(g['V']); Sigma.update(g['Sigma']); P.extend(g['P'])
                return {"V": sorted(list(V)), "Sigma": sorted(list(Sigma)), "P": P, "S": S, "explanation": explanation}
            else:
                # Handle as a single, non-concatenated language
                explanation = "The language has dependent variables that could not be split, so a single grammar was constructed to handle all dependencies simultaneously."
                return self._generate_from_terms(self.terms, start_symbol_name)

        except ValueError as e:
            # Fallback or error
            return {"V": {}, "Sigma": {}, "P": [f"Error: {e}"], "S": "", "explanation": f"Could not generate grammar: {e}"}

    def _parse_and_unfold_terms(self):
        """Parses and expands terms with composite exponents like a^(n+m)."""
        super()._parse_terms() # Call the original parser first
        unfolded_terms = []
        for term in self.terms:
            if len(term['coeffs']) > 1: # e.g., exponent "n+m" has 2 coefficients
                # Unfold this term
                for var, coeff in term['coeffs'].items():
                    if coeff == 1:
                        unfolded_terms.append({'symbol': term['symbol'], 'coeffs': {var: 1}, 'const': 0})
                    # Note: This simplification handles sums like n+m, but not 2n+m etc.
                if term['const'] > 0:
                     unfolded_terms.append({'symbol': term['symbol'], 'coeffs': {}, 'const': term['const']})
            else:
                unfolded_terms.append(term)
        self.terms = unfolded_terms

    def _find_concatenation_split(self):
        """Tries to find a split point in the term list where variables are disjoint."""
        num_terms = len(self.terms)
        for i in range(1, num_terms):
            part1_terms = self.terms[:i]
            part2_terms = self.terms[i:]
            
            vars1 = set()
            for t in part1_terms: vars1.update(t['coeffs'].keys())
            
            vars2 = set()
            for t in part2_terms: vars2.update(t['coeffs'].keys())
            
            if not vars1.isdisjoint(vars2):
                continue # Variables overlap, not a valid split point
            
            # Found a valid split! Decompose and recurse.
            left_parts = self._split_part(part1_terms)
            right_parts = self._split_part(part2_terms)
            return left_parts + right_parts
            
        return [self.terms] # No split found, return the whole thing as one part

    def _split_part(self, terms):
        """Helper to recursively split a part further if possible."""
        # This is a simplified version; a full implementation would recurse
        # For now, we just check once.
        temp_gen = CFGGenerator("") # Create a temporary instance to use its methods
        temp_gen.terms = terms
        split = temp_gen._find_concatenation_split()
        return split

    def _generate_from_terms(self, terms, start_symbol_name):
        """Generates a grammar for a list of terms assumed to be one cohesive language."""
        V, Sigma, P = {start_symbol_name}, set(), []
        
        all_vars = set()
        for t in terms:
            all_vars.update(t['coeffs'].keys())
            Sigma.add(t['symbol'])

        # Create one non-terminal per variable
        var_nonterminals = {var: f"N_{var}" for var in all_vars}
        V.update(var_nonterminals.values())

        # Main production rule: S -> consts + non_terminals
        const_str = "".join([t['symbol'] * t['const'] for t in terms if t['const'] > 0])
        nt_str = "".join(sorted(var_nonterminals.values()))
        main_rhs = const_str + nt_str
        P.append(f"{start_symbol_name} -> {main_rhs if main_rhs else 'ε'}")
        
        # Productions for each variable's non-terminal
        for var, nt_name in var_nonterminals.items():
            # Build the recursive part, e.g., a...b for a^n...b^n
            lhs = "".join([t['symbol'] * t['coeffs'].get(var, 0) for t in terms if t['coeffs'].get(var, 0) > 0 and t['symbol'] in Sigma])
            rhs = "".join([t['symbol'] * abs(t['coeffs'].get(var, 0)) for t in terms if t['coeffs'].get(var, 0) < 0 and t['symbol'] in Sigma])
            
            # Split lhs for the recursive call
            mid_idx = len(lhs) // 2
            prefix = lhs[:mid_idx]
            suffix = lhs[mid_idx:] + rhs
            
            P.append(f"{nt_name} -> {prefix}{nt_name}{suffix} | ε")
            
        return {"V": V, "Sigma": Sigma, "P": P, "S": start_symbol_name}

class NPDAScreen(tk.Frame):
    """The screen for generating an NPDA for a given language."""
    def __init__(self, parent, controller):
        super().__init__(parent, bg=controller.colors["bg_content"])
        self.controller = controller
        
        header = tk.Frame(self, bg="white", padx=20, pady=10)
        header.pack(fill="x", side="top", pady=(0,1))
        StyledButton(header, text="← Back to Menu", width=180, height=40, command=lambda: controller.show_frame("MainMenu"), bg=controller.colors["accent_secondary"], fg="white", hover_color=controller.colors["accent_secondary_hover"], font=controller.fonts["body"]).pack(side="left")

        self.main_canvas = tk.Canvas(self, bg=controller.colors["bg_content"], highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient="vertical", command=self.main_canvas.yview)
        self.scrollable_frame = tk.Frame(self.main_canvas, bg=controller.colors["bg_content"])
        self.scrollable_frame.bind("<Configure>", lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all")))
        self.bind_all("<MouseWheel>", self._on_mousewheel)
        self.main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.main_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.main_canvas.pack(side="left", fill="both", expand=True)

        self._create_npda_gen_content(self.scrollable_frame)

    def _on_mousewheel(self, event):
        if event.delta: self.main_canvas.yview_scroll(-1 * (event.delta // 120), "units")
        else:
            if event.num == 5: self.main_canvas.yview_scroll(1, "units")
            elif event.num == 4: self.main_canvas.yview_scroll(-1, "units")

    def _create_npda_gen_content(self, parent):
        add_text(parent, "NPDA Generator", self.controller, "h1")
        add_text(parent, "Enter a language description to generate a Non-deterministic Pushdown Automaton for it.", self.controller, "body")

        input_frame = tk.Frame(parent, bg="white", padx=25, pady=25)
        input_frame.pack(pady=20, padx=40, fill="x")
        dark_fg = self.controller.colors["text_dark"]
        
        tk.Label(input_frame, text="Language L = {", font=self.controller.fonts['h2'], bg="white", fg=dark_fg).grid(row=0, column=0, sticky='w')
        self.npda_lang_entry = tk.Entry(input_frame, font=self.controller.fonts['code'], width=50); self.npda_lang_entry.grid(row=0, column=1, sticky='ew'); self.npda_lang_entry.insert(0, "w in {a,b,c}* | #a(w) = #b(w)")
        tk.Label(input_frame, text="}", font=self.controller.fonts['h2'], bg="white", fg=dark_fg).grid(row=0, column=2, sticky='w')
        
        help_icon = tk.Label(input_frame, text="?", font=("Helvetica", 12, "bold"), bg="#bdc3c7", fg="white", relief="flat", padx=5, pady=2); help_icon.grid(row=0, column=3, sticky='w', padx=(10,0))
        tooltip_text = "Enter a language description.\n\nExamples:\n- a^n b^n\n- #a(w) = #b(w)\n- #a(w) = #b(w) + #c(w)"
        HelpTooltip(help_icon, text=tooltip_text)

        input_frame.grid_columnconfigure(1, weight=1)
        StyledButton(input_frame, text="Generate NPDA", command=self._run_npda_generator, bg=self.controller.colors['accent_primary'], fg='white', hover_color=self.controller.colors['accent_hover'], font=self.controller.fonts['button']).grid(row=1, column=1, pady=20, sticky='e')
        
        self.npda_results_frame = tk.Frame(parent, bg=self.cget("bg"), padx=40)
        self.npda_results_frame.pack(fill='both', expand=True, pady=(0,20))

    def _run_npda_generator(self):
        for widget in self.npda_results_frame.winfo_children(): widget.destroy()
        try:
            lang_str = self.npda_lang_entry.get()
            generator = NPDAGenerator(lang_str)
            result = generator.run()
            self.display_npda_results(result)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def display_npda_results(self, result):
        dark_fg = self.controller.colors["text_dark"]
        tk.Label(self.npda_results_frame, text="Generated NPDA", font=self.controller.fonts['h2'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        
        tk.Label(self.npda_results_frame, text="Method:", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        explanation_text = tk.Text(self.npda_results_frame, font=self.controller.fonts['body'], height=5, wrap='word', bg=self.controller.colors['code_bg'], relief='solid', bd=1)
        explanation_text.pack(fill='x', expand=True, pady=(0,10))
        explanation_text.insert('end', result['explanation'])
        explanation_text.config(state='disabled')

        tk.Label(self.npda_results_frame, text="NPDA M = (Q, Σ, Γ, δ, q₀, Z₀, F):", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        tk.Label(self.npda_results_frame, text=f"Q = {{ {', '.join(result['Q'])} }}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.npda_results_frame, text=f"Σ = {{ {', '.join(result['Sigma'])} }}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.npda_results_frame, text=f"Γ = {{ {', '.join(result['Gamma'])} }}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.npda_results_frame, text=f"q₀ = {result['q0']}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.npda_results_frame, text=f"Z₀ = {result['Z0']}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.npda_results_frame, text=f"F = {{ {', '.join(result['F'])} }}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        
        tk.Label(self.npda_results_frame, text="Transition Functions δ:", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        p_text = tk.Text(self.npda_results_frame, font=self.controller.fonts['code'], height=10, wrap='word', bg=self.controller.colors['code_bg'], relief='solid', bd=1)
        p_text.pack(fill='x', expand=True)
        for line in result['delta']:
            p_text.insert('end', line + '\n')
        p_text.config(state='disabled')

class NPDAGenerator(LanguageAnalyzer):
    """Generates an NPDA for a given language description."""
    def run(self):
        # Use the parent analyzer to figure out what kind of language we have
        analysis_result = super().run()
        if not analysis_result['cfl']:
            raise ValueError("Cannot generate an NPDA for a non-context-free language.")
        
        # Dispatch to the correct NPDA construction method
        proof_type = analysis_result['proof_type']
        if proof_type == 'equal_counts':
            return self._generate_pda_equal_counts(analysis_result)
        elif proof_type == 'equal_counts_sum':
            return self._generate_pda_equal_counts_sum(analysis_result)
        elif proof_type == 'is_cfl': # From exponent analysis
            return self._generate_pda_from_linear_groups(analysis_result)
        else:
            # Fallback for simple cases like regular languages
            return self._generate_pda_simple(analysis_result)

    def _generate_pda_simple(self, result):
        # A simple placeholder for other CFL types
        return {
            'Q': {'q0', 'qf'}, 'Sigma': {'a', 'b', '...'}, 'Gamma': {'Z'}, 'q0': 'q0', 'Z0': 'Z', 'F': {'qf'},
            'delta': ["δ(q0, a, Z) = {(q0, aZ)}", "(Further transitions depend on specific grammar...)"],
            'explanation': "The language is context-free. A standard construction can convert its CFG to a PDA."
        }

    def _generate_pda_equal_counts(self, result):
        s = result['details']['symbols']
        s0, s1 = s[0], s[1]
        
        # Find any other symbols in the alphabet
        alphabet_symbols = set(re.findall(r'\{([a-z, ]+)\}', self.raw_str)[0].replace(' ','').split(','))
        other_symbols = alphabet_symbols - set(s)

        explanation = f"This NPDA uses its stack to balance the number of '{s0}'s and '{s1}'s. It pushes for one symbol and pops for the other. Other symbols like {', '.join(other_symbols) if other_symbols else 'none'} are ignored (they do not change the stack)."
        q, Z = 'q', '⊥'
        S0, S1 = s0.upper(), s1.upper()

        delta = [
            f"δ({q}, ε, {Z}) = {{({q}, ε)}}         (Accept if stack is empty)",
            # Reading s0
            f"δ({q}, {s0}, {Z}) = {{({q}, {S0}{Z})}}",
            f"δ({q}, {s0}, {S0}) = {{({q}, {S0}{S0})}}",
            f"δ({q}, {s0}, {S1}) = {{({q}, ε)}}",
            # Reading s1
            f"δ({q}, {s1}, {Z}) = {{({q}, {S1}{Z})}}",
            f"δ({q}, {s1}, {S1}) = {{({q}, {S1}{S1})}}",
            f"δ({q}, {s1}, {S0}) = {{({q}, ε)}}",
        ]
        # Add rules for other symbols
        for other in other_symbols:
            delta.append(f"δ({q}, {other}, {S0}) = {{({q}, {S0})}}         (Ignore '{other}')")
            delta.append(f"δ({q}, {other}, {S1}) = {{({q}, {S1})}}")
            delta.append(f"δ({q}, {other}, {Z}) = {{({q}, {Z})}}")

        return {'Q': {q}, 'Sigma': alphabet_symbols, 'Gamma': {S0, S1, Z}, 'q0': q, 'Z0': Z, 'F': {q}, 'delta': delta, 'explanation': explanation}

    def _generate_pda_equal_counts_sum(self, result):
        a, b, c = result['details']['symbols']
        alphabet_symbols = set(re.findall(r'\{([a-z, ]+)\}', self.raw_str)[0].replace(' ','').split(','))
        
        explanation = f"This NPDA balances '{a}' against '{b}' and '{c}'. It pushes a symbol 'A' for each '{a}' read. It pushes a symbol 'X' for each '{b}' or '{c}' read. It can cancel an 'A' with an 'X'."
        q, Z = 'q', '⊥'
        
        delta = [
            f"δ({q}, ε, {Z}) = {{({q}, ε)}}",
            # Reading 'a'
            f"δ({q}, {a}, {Z}) = {{({q}, A{Z})}}",
            f"δ({q}, {a}, A) = {{({q}, AA)}}",
            f"δ({q}, {a}, X) = {{({q}, ε)}}",
            # Reading 'b' or 'c'
            f"δ({q}, {b}, {Z}) = {{({q}, X{Z})}}",
            f"δ({q}, {c}, {Z}) = {{({q}, X{Z})}}",
            f"δ({q}, {b}, X) = {{({q}, XX)}}",
            f"δ({q}, {c}, X) = {{({q}, XX)}}",
            f"δ({q}, {b}, A) = {{({q}, ε)}}",
            f"δ({q}, {c}, A) = {{({q}, ε)}}",
        ]
        return {'Q': {q}, 'Sigma': alphabet_symbols, 'Gamma': {'A', 'X', Z}, 'q0': q, 'Z0': Z, 'F': {q}, 'delta': delta, 'explanation': explanation}

    def _generate_pda_from_linear_groups(self, result):
        # A more complex case, let's build a simple multi-state PDA
        super().__init__(self.raw_str)
        self._parse_terms()
        groups = self._get_dependency_groups()

        explanation = f"The language is decomposed into {len(groups)} sequential, independent CFLs. The NPDA transitions from one sub-machine to the next to process each part."
        
        Q, Sigma, Gamma, delta, F = {'q_start', 'q_final'}, set(), {'Z'}, [], {'q_final'}
        q_current = 'q_start'
        
        for i, group_indices in enumerate(groups):
            group_terms = [self.terms[j] for j in group_indices]
            group_vars = sorted(list(set.union(*(set(t['coeffs']) for t in group_terms))))
            
            q_next = f"q{i+1}"
            Q.add(q_next)
            
            # Create PDA for this group
            if not group_vars: # Regular part
                const_str = "".join([t['symbol'] * t['const'] for t in group_terms])
                Sigma.update(list(const_str))
                delta.append(f"δ({q_current}, {const_str}, X) = {{({q_next}, X)}} for all X in Γ")
            else: # CFL part (e.g. a^n b^n)
                # This is a simplification for a^n b^n like structures
                var = group_vars[0] # Assume one var for simplicity
                prefix = "".join([t['symbol']*t['coeffs'].get(var,0) for t in group_terms if t['coeffs'].get(var,0) > 0])
                suffix = "".join([t['symbol']*abs(t['coeffs'].get(var,0)) for t in group_terms if t['coeffs'].get(var,0) < 0])
                stack_sym = var.upper()
                Gamma.add(stack_sym)
                Sigma.update(list(prefix + suffix))

                delta.append(f"δ({q_current}, {prefix}, X) = {{({q_current}, {stack_sym}X)}} for all X in Γ")
                delta.append(f"δ({q_current}, {suffix}, {stack_sym}) = {{({q_current}, ε)}}")
                delta.append(f"δ({q_current}, ε, Z) = {{({q_next}, Z)}}")
            
            q_current = q_next
        
        # Final transition
        delta.append(f"δ({q_current}, ε, Z) = {{({q_final}, Z)}}")

        return {'Q': Q, 'Sigma': Sigma, 'Gamma': Gamma, 'q0': 'q_start', 'Z0': 'Z', 'F': F, 'delta': delta, 'explanation': explanation}

class CFGtoNPDAScreen(tk.Frame):
    """The screen for converting a CFG to an NPDA."""
    def __init__(self, parent, controller):
        super().__init__(parent, bg=controller.colors["bg_content"])
        self.controller = controller
        
        header = tk.Frame(self, bg="white", padx=20, pady=10)
        header.pack(fill="x", side="top", pady=(0,1))
        StyledButton(header, text="← Back to Menu", width=180, height=40, command=lambda: controller.show_frame("MainMenu"), bg=controller.colors["accent_secondary"], fg="white", hover_color=controller.colors["accent_secondary_hover"], font=controller.fonts["body"]).pack(side="left")

        self.main_canvas = tk.Canvas(self, bg=controller.colors["bg_content"], highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient="vertical", command=self.main_canvas.yview)
        self.scrollable_frame = tk.Frame(self.main_canvas, bg=controller.colors["bg_content"])
        self.scrollable_frame.bind("<Configure>", lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all")))
        self.bind_all("<MouseWheel>", self._on_mousewheel)
        self.main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.main_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.main_canvas.pack(side="left", fill="both", expand=True)

        self._create_cfg_to_npda_content(self.scrollable_frame)

    def _on_mousewheel(self, event):
        if event.delta: self.main_canvas.yview_scroll(-1 * (event.delta // 120), "units")
        else:
            if event.num == 5: self.main_canvas.yview_scroll(1, "units")
            elif event.num == 4: self.main_canvas.yview_scroll(-1, "units")

    def _create_cfg_to_npda_content(self, parent):
        add_text(parent, "CFG to NPDA Converter", self.controller, "h1")
        add_text(parent, "Enter a CFG to generate the transitions of an equivalent NPDA.", self.controller, "body")

        input_frame = tk.Frame(parent, bg="white", padx=25, pady=25)
        input_frame.pack(pady=20, padx=40, fill="x")
        dark_fg = self.controller.colors["text_dark"]
        
        tk.Label(input_frame, text="Grammar (CFG)", font=self.controller.fonts['h2'], bg="white", fg=dark_fg).grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 10))
        tk.Label(input_frame, text="Non-Terminals (V):", bg="white", fg=dark_fg).grid(row=1, column=0, sticky='w')
        self.cn_v_entry = tk.Entry(input_frame, font=self.controller.fonts['code']); self.cn_v_entry.grid(row=1, column=1, sticky='ew', padx=5, pady=2); self.cn_v_entry.insert(0, "S, S1, S2")
        tk.Label(input_frame, text="Terminals (Σ):", bg="white", fg=dark_fg).grid(row=2, column=0, sticky='w')
        self.cn_sigma_entry = tk.Entry(input_frame, font=self.controller.fonts['code']); self.cn_sigma_entry.grid(row=2, column=1, sticky='ew', padx=5, pady=2); self.cn_sigma_entry.insert(0, "a, b, c")
        tk.Label(input_frame, text="Start Symbol (S):", bg="white", fg=dark_fg).grid(row=3, column=0, sticky='w')
        self.cn_s_entry = tk.Entry(input_frame, font=self.controller.fonts['code'], width=5); self.cn_s_entry.grid(row=3, column=1, sticky='w', padx=5, pady=2); self.cn_s_entry.insert(0, "S")
        tk.Label(input_frame, text="Productions (P):", bg="white", fg=dark_fg).grid(row=4, column=0, sticky='nw')
        self.cn_p_text = tk.Text(input_frame, font=self.controller.fonts['code'], height=4, width=40); self.cn_p_text.grid(row=4, column=1, sticky='ew', padx=5, pady=2); self.cn_p_text.insert("1.0", "S -> S1 | S2\nS1 -> aS1b | ε\nS2 -> a | bS2c")
        
        input_frame.grid_columnconfigure(1, weight=1)
        StyledButton(input_frame, text="Convert to NPDA", command=self._run_cfg_to_npda, bg=self.controller.colors['accent_primary'], fg='white', hover_color=self.controller.colors['accent_hover'], font=self.controller.fonts['button']).grid(row=5, column=1, pady=20, sticky='e')
        
        self.cn_results_frame = tk.Frame(parent, bg=self.cget("bg"), padx=40)
        self.cn_results_frame.pack(fill='both', expand=True, pady=(0,20))

    def _run_cfg_to_npda(self):
        for widget in self.cn_results_frame.winfo_children(): widget.destroy()
        try:
            v = {v.strip() for v in self.cn_v_entry.get().split(',')}
            sigma = {t.strip() for t in self.cn_sigma_entry.get().split(',')}
            s = self.cn_s_entry.get().strip()
            productions = defaultdict(list)
            raw_productions = self.cn_p_text.get("1.0", "end").strip().split('\n')
            for line in raw_productions:
                if '->' not in line: continue
                lhs, rhs_part = line.split('->')
                lhs = lhs.strip()
                for rhs in rhs_part.split('|'): productions[lhs].append(rhs.strip())
            
            grammar = {"V": v, "Sigma": sigma, "S": s, "P": dict(productions)}
            converter = CFGtoNPDAConverter(grammar)
            result = converter.run()
            self.display_cfg_to_npda_results(result)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def display_cfg_to_npda_results(self, result):
        dark_fg = self.controller.colors["text_dark"]
        tk.Label(self.cn_results_frame, text="Generated NPDA Transitions", font=self.controller.fonts['h2'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        
        tk.Label(self.cn_results_frame, text="Method:", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        tk.Label(self.cn_results_frame, text=result['explanation'], font=self.controller.fonts['body'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')

        tk.Label(self.cn_results_frame, text="NPDA M = (Q, Σ, Γ, δ, q, S, ∅):", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        tk.Label(self.cn_results_frame, text=f"Q = {{q}}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.cn_results_frame, text=f"Σ = {{ {', '.join(sorted(result['Sigma']))} }}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.cn_results_frame, text=f"Γ = {{ {', '.join(sorted(result['Gamma']))} }}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.cn_results_frame, text=f"S = {result['S']}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')

        tk.Label(self.cn_results_frame, text="Transition Functions δ:", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        p_text = tk.Text(self.cn_results_frame, font=self.controller.fonts['code'], height=12, wrap='word', bg=self.controller.colors['code_bg'], relief='solid', bd=1)
        p_text.pack(fill='x', expand=True)
        for line in result['delta']: p_text.insert('end', line + '\n')
        p_text.config(state='disabled')


class CFGtoNPDAConverter:
    """Converts a given CFG to an equivalent NPDA that accepts by empty stack."""
    def __init__(self, grammar):
        self.grammar = grammar
        self.v = grammar['V']
        self.sigma = grammar['Sigma']
        self.s = grammar['S']
        self.p = grammar['P']

    def _is_gnf(self):
        """Checks if the grammar is in Greibach Normal Form."""
        for lhs, rhss in self.p.items():
            for rhs in rhss:
                if not rhs or rhs[0] not in self.sigma:
                    return False # Must start with a terminal
                for char in rhs[1:]:
                    if char not in self.v:
                        return False # Rest must be non-terminals
        return True

    def run(self):
        if self._is_gnf():
            return self._convert_from_gnf()
        else:
            return self._convert_standard()

    def _convert_standard(self):
        explanation = "Used the standard algorithm for converting any CFG to an NPDA. This method uses ε-transitions to replace non-terminals on the stack."
        gamma = self.v.union(self.sigma)
        delta = []
        
        # Rule 1: For each production A -> α, add δ(q, ε, A) = (q, α)
        for lhs, rhss in self.p.items():
            for rhs in rhss:
                delta.append(f"δ(q, ε, {lhs}) = {{ (q, {rhs if rhs else 'ε'}) }}")
        
        # Rule 2: For each terminal a, add δ(q, a, a) = (q, ε)
        for terminal in self.sigma:
            delta.append(f"δ(q, {terminal}, {terminal}) = {{ (q, ε) }}")

        return {"Sigma": self.sigma, "Gamma": gamma, "S": self.s, "delta": delta, "explanation": explanation}

    def _convert_from_gnf(self):
        explanation = "Detected Greibach Normal Form (GNF). Used the optimized GNF-to-NPDA conversion, which avoids ε-transitions for productions."
        gamma = self.v
        delta = []
        
        # For each production A -> aα, add δ(q, a, A) = (q, α)
        for lhs, rhss in self.p.items():
            for rhs in rhss:
                terminal = rhs[0]
                alpha = rhs[1:] if len(rhs) > 1 else "ε"
                delta.append(f"δ(q, {terminal}, {lhs}) = {{ (q, {alpha}) }}")

        return {"Sigma": self.sigma, "Gamma": gamma, "S": self.s, "delta": delta, "explanation": explanation}

class NPDAtoFinalStateScreen(tk.Frame):
    """Screen for converting an empty stack NPDA to a final state NPDA."""
    def __init__(self, parent, controller):
        super().__init__(parent, bg=controller.colors["bg_content"])
        self.controller = controller
        
        header = tk.Frame(self, bg="white", padx=20, pady=10)
        header.pack(fill="x", side="top", pady=(0,1))
        StyledButton(header, text="← Back to Menu", width=180, height=40, command=lambda: controller.show_frame("MainMenu"), bg=controller.colors["accent_secondary"], fg="white", hover_color=controller.colors["accent_secondary_hover"], font=controller.fonts["body"]).pack(side="left")

        self.main_canvas = tk.Canvas(self, bg=controller.colors["bg_content"], highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient="vertical", command=self.main_canvas.yview)
        self.scrollable_frame = tk.Frame(self.main_canvas, bg=controller.colors["bg_content"])
        self.scrollable_frame.bind("<Configure>", lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all")))
        self.bind_all("<MouseWheel>", self._on_mousewheel)
        self.main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.main_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.main_canvas.pack(side="left", fill="both", expand=True)

        self._create_content(self.scrollable_frame)

    def _on_mousewheel(self, event):
        if event.delta: self.main_canvas.yview_scroll(-1 * (event.delta // 120), "units")
        else:
            if event.num == 5: self.main_canvas.yview_scroll(1, "units")
            elif event.num == 4: self.main_canvas.yview_scroll(-1, "units")

    def _create_content(self, parent):
        add_text(parent, "NPDA (Empty Stack) to NPDA (Final State)", self.controller, "h1")
        add_text(parent, "Enter an NPDA that accepts by empty stack to convert it.", self.controller, "body")

        input_frame = tk.Frame(parent, bg="white", padx=25, pady=25)
        input_frame.pack(pady=20, padx=40, fill="x")
        dark_fg = self.controller.colors["text_dark"]
        
        tk.Label(input_frame, text="Original NPDA (M)", font=self.controller.fonts['h2'], bg="white", fg=dark_fg).grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 10))
        tk.Label(input_frame, text="States (Q):", bg="white", fg=dark_fg).grid(row=1, column=0, sticky='w')
        self.m_q_entry = tk.Entry(input_frame, font=self.controller.fonts['code']); self.m_q_entry.grid(row=1, column=1, sticky='ew', padx=5, pady=2); self.m_q_entry.insert(0, "q")
        
        tk.Label(input_frame, text="Stack Alphabet (Γ):", bg="white", fg=dark_fg).grid(row=2, column=0, sticky='w')
        self.m_gamma_entry = tk.Entry(input_frame, font=self.controller.fonts['code']); self.m_gamma_entry.grid(row=2, column=1, sticky='ew', padx=5, pady=2); self.m_gamma_entry.insert(0, "a, b, ⊥")

        tk.Label(input_frame, text="Start State (q₀):", bg="white", fg=dark_fg).grid(row=3, column=0, sticky='w')
        self.m_q0_entry = tk.Entry(input_frame, font=self.controller.fonts['code'], width=5); self.m_q0_entry.grid(row=3, column=1, sticky='w', padx=5, pady=2); self.m_q0_entry.insert(0, "q")
        
        tk.Label(input_frame, text="Start Symbol (Z₀):", bg="white", fg=dark_fg).grid(row=4, column=0, sticky='w')
        self.m_z0_entry = tk.Entry(input_frame, font=self.controller.fonts['code'], width=5); self.m_z0_entry.grid(row=4, column=1, sticky='w', padx=5, pady=2); self.m_z0_entry.insert(0, "⊥")

        tk.Label(input_frame, text="Transitions (δ):", bg="white", fg=dark_fg).grid(row=5, column=0, sticky='nw')
        self.m_delta_text = tk.Text(input_frame, font=self.controller.fonts['code'], height=8, width=50); self.m_delta_text.grid(row=5, column=1, sticky='ew', padx=5, pady=2)
        self.m_delta_text.insert("1.0", "q,a,⊥ -> q,a⊥\nq,a,a -> q,aa\nq,a,b -> q,ε\nq,b,⊥ -> q,b⊥\nq,b,b -> q,bb\nq,b,a -> q,ε")
        
        input_frame.grid_columnconfigure(1, weight=1)
        StyledButton(input_frame, text="Convert to Final State NPDA", command=self._run_conversion, bg=self.controller.colors['accent_primary'], fg='white', hover_color=self.controller.colors['accent_hover'], font=self.controller.fonts['button']).grid(row=6, column=1, pady=20, sticky='e')
        
        self.m_results_frame = tk.Frame(parent, bg=self.cget("bg"), padx=40)
        self.m_results_frame.pack(fill='both', expand=True, pady=(0,20))

    def _run_conversion(self):
        for widget in self.m_results_frame.winfo_children(): widget.destroy()
        try:
            Q = {q.strip() for q in self.m_q_entry.get().split(',')}
            Gamma = {g.strip() for g in self.m_gamma_entry.get().split(',')}
            q0 = self.m_q0_entry.get().strip()
            Z0 = self.m_z0_entry.get().strip()
            delta_raw = self.m_delta_text.get("1.0", "end").strip().split('\n')
            
            converter = NPDAtoFinalStateConverter(Q, Gamma, q0, Z0, delta_raw)
            result = converter.run()
            self.display_conversion_results(result)
        except Exception as e:
            messagebox.showerror("Conversion Error", str(e))

    def display_conversion_results(self, result):
        dark_fg = self.controller.colors["text_dark"]
        tk.Label(self.m_results_frame, text="Generated NPDA (Accepts by Final State)", font=self.controller.fonts['h2'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        
        tk.Label(self.m_results_frame, text="Method:", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        explanation_text = tk.Text(self.m_results_frame, font=self.controller.fonts['body'], height=6, wrap='word', bg=self.controller.colors['code_bg'], relief='solid', bd=1)
        explanation_text.pack(fill='x', expand=True, pady=(0,10))
        explanation_text.insert('end', result['explanation'])
        explanation_text.config(state='disabled')

        tk.Label(self.m_results_frame, text="New NPDA M' = (Q', Σ, Γ', δ', q₀', Z₀', F'):", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        tk.Label(self.m_results_frame, text=f"Q' = {{ {', '.join(sorted(result['Q_prime']))} }}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.m_results_frame, text=f"Γ' = {{ {', '.join(sorted(result['Gamma_prime']))} }}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.m_results_frame, text=f"q₀' = {result['q0_prime']}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.m_results_frame, text=f"Z₀' = {result['Z0_prime']}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        tk.Label(self.m_results_frame, text=f"F' = {{ {', '.join(result['F_prime'])} }}", font=self.controller.fonts['code'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        
        tk.Label(self.m_results_frame, text="New Transition Functions δ':", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        p_text = tk.Text(self.m_results_frame, font=self.controller.fonts['code'], height=12, wrap='word', bg=self.controller.colors['code_bg'], relief='solid', bd=1)
        p_text.pack(fill='x', expand=True)
        for line in result['delta_prime']:
            p_text.insert('end', line + '\n')
        p_text.config(state='disabled')


class NPDAtoFinalStateConverter:
    """Converts an NPDA that accepts by empty stack to one that accepts by final state."""
    def __init__(self, Q, Gamma, q0, Z0, delta_raw):
        self.Q = Q; self.Gamma = Gamma; self.q0 = q0; self.Z0 = Z0; self.delta_raw = delta_raw

    def run(self):
        q0_prime, qf_prime, Z0_prime = 'q₀\'', 'qf\'', 'Z₀\''
        Q_prime, Gamma_prime, F_prime = self.Q.union({q0_prime, qf_prime}), self.Gamma.union({Z0_prime}), {qf_prime}
        delta_prime = []
        explanation = "A new start state q₀' and final state qf' are created. A new stack symbol Z₀' marks the true bottom of the stack.\n\n"
        explanation += "1. The new machine starts by pushing the original start symbol (Z₀) onto the new stack bottom marker (Z₀') and transitioning to the original start state (q₀).\n"
        delta_prime.append(f"δ'({q0_prime}, ε, {Z0_prime}) = {{({self.q0}, {self.Z0}{Z0_prime})}}")
        explanation += "2. All original transitions from M are copied to M'.\n"
        delta_prime.append("\n--- Original Transitions ---")
        for line in self.delta_raw:
            if '->' in line:
                left, right = line.split('->', 1)
                delta_prime.append(f"δ'({left.strip()}) = {{{{{right.strip()}}}}}")
        explanation += "\n3. For every original state q, a new transition is added to enter the final state qf' when the new bottom-of-stack marker Z₀' is seen.\n"
        delta_prime.append("\n--- New Final State Transitions ---")
        for q in self.Q:
            delta_prime.append(f"δ'({q}, ε, {Z0_prime}) = {{({qf_prime}, ε)}}")
        return {'Q_prime': Q_prime, 'Gamma_prime': Gamma_prime, 'q0_prime': q0_prime, 'Z0_prime': Z0_prime, 'F_prime': F_prime, 'delta_prime': delta_prime, 'explanation': explanation}

class NPDAtoEmptyStackScreen(tk.Frame):
    """Screen for converting a final state NPDA to an empty stack NPDA."""
    def __init__(self, parent, controller):
        super().__init__(parent, bg=controller.colors["bg_content"])
        self.controller = controller
        
        header = tk.Frame(self, bg="white", padx=20, pady=10)
        header.pack(fill="x", side="top", pady=(0,1))
        StyledButton(header, text="← Back to Menu", width=180, height=40, command=lambda: controller.show_frame("MainMenu"), bg=controller.colors["accent_secondary"], fg="white", hover_color=controller.colors["accent_secondary_hover"], font=controller.fonts["body"]).pack(side="left")

        self.main_canvas = tk.Canvas(self, bg=controller.colors["bg_content"], highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient="vertical", command=self.main_canvas.yview)
        self.scrollable_frame = tk.Frame(self.main_canvas, bg=controller.colors["bg_content"])
        self.scrollable_frame.bind("<Configure>", lambda e: self.main_canvas.configure(scrollregion=self.main_canvas.bbox("all")))
        self.bind_all("<MouseWheel>", self._on_mousewheel)
        self.main_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.main_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.main_canvas.pack(side="left", fill="both", expand=True)

        self._create_content(self.scrollable_frame)

    def _on_mousewheel(self, event):
        if event.delta: self.main_canvas.yview_scroll(-1 * (event.delta // 120), "units")
        else:
            if event.num == 5: self.main_canvas.yview_scroll(1, "units")
            elif event.num == 4: self.main_canvas.yview_scroll(-1, "units")

    def _create_content(self, parent):
        add_text(parent, "NPDA (Final State) to NPDA (Empty Stack)", self.controller, "h1")
        add_text(parent, "Enter an NPDA that accepts by final state to convert it.", self.controller, "body")

        input_frame = tk.Frame(parent, bg="white", padx=25, pady=25)
        input_frame.pack(pady=20, padx=40, fill="x")
        dark_fg = self.controller.colors["text_dark"]
        
        tk.Label(input_frame, text="Original NPDA (M)", font=self.controller.fonts['h2'], bg="white", fg=dark_fg).grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 10))
        tk.Label(input_frame, text="Final States (F):", bg="white", fg=dark_fg).grid(row=1, column=0, sticky='w')
        self.m_f_entry = tk.Entry(input_frame, font=self.controller.fonts['code']); self.m_f_entry.grid(row=1, column=1, sticky='ew', padx=5, pady=2); self.m_f_entry.insert(0, "qf")
        
        tk.Label(input_frame, text="Transitions (δ):", bg="white", fg=dark_fg).grid(row=2, column=0, sticky='nw')
        self.m_es_delta_text = tk.Text(input_frame, font=self.controller.fonts['code'], height=8, width=50); self.m_es_delta_text.grid(row=2, column=1, sticky='ew', padx=5, pady=2)
        self.m_es_delta_text.insert("1.0", "q0,a,Z -> q0,AZ\nq0,b,A -> q1,ε\nq1,b,A -> q1,ε\nq1,ε,Z -> qf,Z")
        
        input_frame.grid_columnconfigure(1, weight=1)
        StyledButton(input_frame, text="Convert to Empty Stack NPDA", command=self._run_conversion_es, bg=self.controller.colors['accent_primary'], fg='white', hover_color=self.controller.colors['accent_hover'], font=self.controller.fonts['button']).grid(row=3, column=1, pady=20, sticky='e')
        
        self.m_es_results_frame = tk.Frame(parent, bg=self.cget("bg"), padx=40)
        self.m_es_results_frame.pack(fill='both', expand=True, pady=(0,20))

    def _run_conversion_es(self):
        for widget in self.m_es_results_frame.winfo_children(): widget.destroy()
        try:
            F = {f.strip() for f in self.m_f_entry.get().split(',')}
            delta_raw = self.m_es_delta_text.get("1.0", "end").strip().split('\n')
            
            # We don't need all NPDA components, just F and delta
            converter = NPDAtoEmptyStackConverter(F, delta_raw)
            result = converter.run()
            self.display_conversion_es_results(result)
        except Exception as e:
            messagebox.showerror("Conversion Error", str(e))

    def display_conversion_es_results(self, result):
        dark_fg = self.controller.colors["text_dark"]
        tk.Label(self.m_es_results_frame, text="Generated NPDA (Accepts by Empty Stack)", font=self.controller.fonts['h2'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w')
        
        tk.Label(self.m_es_results_frame, text="Method:", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        explanation_text = tk.Text(self.m_es_results_frame, font=self.controller.fonts['body'], height=6, wrap='word', bg=self.controller.colors['code_bg'], relief='solid', bd=1)
        explanation_text.pack(fill='x', expand=True, pady=(0,10))
        explanation_text.insert('end', result['explanation'])
        explanation_text.config(state='disabled')

        tk.Label(self.m_es_results_frame, text="New Transition Functions δ':", font=self.controller.fonts['code_bold'], bg=self.cget("bg"), fg=dark_fg).pack(anchor='w', pady=(10,0))
        p_text = tk.Text(self.m_es_results_frame, font=self.controller.fonts['code'], height=12, wrap='word', bg=self.controller.colors['code_bg'], relief='solid', bd=1)
        p_text.pack(fill='x', expand=True)
        for line in result['delta_prime']:
            p_text.insert('end', line + '\n')
        p_text.config(state='disabled')

class CNFConverter:
    """A class to convert a general CFG to Chomsky Normal Form."""
    def __init__(self, V, Sigma, P, S):
        self.V = set(V)
        self.Sigma = set(Sigma)
        self.P = defaultdict(list, P)
        self.S = S
        self.nt_count = 0

    def _new_nt(self):
        """Generates a new, unique non-terminal name."""
        new_name = f"X_{self.nt_count}"
        while new_name in self.V:
            self.nt_count += 1
            new_name = f"X_{self.nt_count}"
        self.nt_count += 1
        self.V.add(new_name)
        return new_name

    def convert(self):
        """Runs the full CNF conversion algorithm in the correct order."""
        # Step 1: START - New start symbol (eliminates S from RHS)
        if any(self.S in p for productions in self.P.values() for p in productions):
            new_S = "S_0"
            self.V.add(new_S)
            self.P[new_S] = [[self.S]]
            self.S = new_S

        # Step 2: DEL - Eliminate epsilon-productions
        self._eliminate_epsilon()

        # Step 3: UNIT - Eliminate unit productions
        self._eliminate_unit_rules()
        
        # Step 4: TERM - Ensure terminals are only in rules of form A -> a
        self._replace_terminals()
        
        # Step 5: BIN - Eliminate rules with more than 2 non-terminals
        self._binarize_long_rules()
        
        # Format for final output
        final_p = {k: ["".join(rhs) for rhs in v] for k, v in self.P.items() if v}
        return {'V': self.V, 'Sigma': self.Sigma, 'P': final_p, 'S': self.S}

    def _eliminate_epsilon(self):
        nullable = set()
        changed = True
        while changed:
            changed = False
            for A in self.V:
                if A not in nullable:
                    for p in self.P.get(A, []):
                        if not p or all(s in nullable for s in p):
                            nullable.add(A)
                            changed = True
                            break
        
        new_P = defaultdict(list)
        for A, productions in self.P.items():
            for p in productions:
                nullable_indices = [i for i, sym in enumerate(p) if sym in nullable]
                for i in range(1 << len(nullable_indices)):
                    new_prod = []
                    omitted_indices = set()
                    for j, idx in enumerate(nullable_indices):
                        if (i >> j) & 1:
                            omitted_indices.add(idx)
                    
                    new_prod = [sym for k, sym in enumerate(p) if k not in omitted_indices]
                    
                    if new_prod and new_prod not in new_P[A]:
                        new_P[A].append(new_prod)
        self.P = new_P

    def _eliminate_unit_rules(self):
        changed = True
        while changed:
            changed = False
            for A in list(self.V):
                for p in list(self.P.get(A, [])):
                    if len(p) == 1 and p[0] in self.V:
                        # It's a unit rule A -> B
                        self.P[A].remove(p)
                        B = p[0]
                        for b_prod in self.P.get(B, []):
                            if b_prod not in self.P[A]:
                                self.P[A].append(b_prod)
                                changed = True

    def _replace_terminals(self):
        term_map = {}
        for term in self.Sigma:
            new_nt = self._new_nt()
            term_map[term] = new_nt
            self.P[new_nt] = [[term]]
        
        new_P = defaultdict(list)
        for A, productions in self.P.items():
            for p in productions:
                if len(p) > 1:
                    new_prod = [term_map.get(s, s) for s in p]
                    new_P[A].append(new_prod)
                else:
                    new_P[A].append(p)
        self.P = new_P

    def _binarize_long_rules(self):
        new_P = defaultdict(list)
        worklist = list(self.P.items())
        
        while worklist:
            A, productions = worklist.pop(0)
            for p in productions:
                if len(p) <= 2:
                    new_P[A].append(p)
                else: # A -> B1 B2 B3...
                    B1 = p[0]
                    rest = p[1:]
                    new_nt = self._new_nt()
                    new_P[A].append([B1, new_nt])
                    worklist.insert(0, (new_nt, [rest])) # Process the rest
        self.P = new_P

class NPDAtoEmptyStackConverter:
    """Converts an NPDA that accepts by final state to one that accepts by empty stack."""
    def __init__(self, F, delta_raw):
        self.F = F
        self.delta_raw = delta_raw
        # Infer Q and Gamma from transitions
        self.Q = set()
        self.Gamma = set()
        for line in delta_raw:
            if '->' in line:
                parts = re.split(r'[,\s\->]+', line)
                if len(parts) >= 5:
                    self.Q.add(parts[0])
                    self.Q.add(parts[3])
                    self.Gamma.add(parts[2])
                    if len(parts[4]) > 1:
                        self.Gamma.update(list(parts[4]))


    def run(self):
        q0_prime = 'q₀\''
        p_drain = 'p_drain'
        Z0_prime = 'Z₀\''

        delta_prime = []
        
        explanation = "A new start state q₀' and a new 'draining' state p_drain are created. A new stack symbol Z₀' marks the true bottom of the stack.\n\n"
        explanation += "1. The new machine starts by pushing the original start symbol Z₀ (inferred from first rule) onto the new stack bottom marker Z₀' and transitioning to the original start state q₀.\n"
        
        # Infer q0 and Z0
        if not self.delta_raw: raise ValueError("No transitions provided.")
        first_rule_parts = re.split(r'[,\s\->]+', self.delta_raw[0])
        q0 = first_rule_parts[0]
        Z0 = first_rule_parts[2]
        delta_prime.append(f"δ'({q0_prime}, ε, {Z0_prime}) = {{({q0}, {Z0}{Z0_prime})}}")

        explanation += "2. All original transitions from M are copied to M'.\n"
        delta_prime.append("\n--- Original Transitions ---")
        for line in self.delta_raw:
                 if '->' in line:
                     left, right = line.split('->', 1)
                     delta_prime.append(f"δ'({left.strip()}) = {{({right.strip()})}}")

        explanation += "\n3. For every original final state qf ∈ F, new ε-transitions are added to enter a 'draining' mode, which empties the stack.\n"
        delta_prime.append("\n--- Draining Transitions ---")
        for qf in self.F:
            for X in self.Gamma.union({Z0_prime}):
                delta_prime.append(f"δ'({qf}, ε, {X}) = {{({p_drain}, ε)}}")
        
        # Add loop on draining state
        for X in self.Gamma.union({Z0_prime}):
                 delta_prime.append(f"δ'({p_drain}, ε, {X}) = {{({p_drain}, ε)}}")
        
        return {'delta_prime': delta_prime, 'explanation': explanation}

def add_text(parent, text, controller, font_key):
    tk.Label(parent, text=text, font=controller.fonts[font_key], justify="left", wraplength=800, anchor="w", bg=parent.cget("bg"), fg=controller.colors["text_dark"], padx=40).pack(fill="x", pady=(10, 0))

if __name__ == "__main__":
    if not NUMPY_AVAILABLE:
        print("Warning: Numpy not found. Using a slower, integer-based method for rank calculation.")
    app = ModernMathGUI()
    app.mainloop()
