import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import subprocess
import os
import threading

class GitDiffGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Git Diff - Verificador de Mudanças")
        self.root.geometry("800x600")
        
        # Variáveis
        self.repo_path = tk.StringVar()
        self.base_branch = tk.StringVar(value="master")
        self.extensions = tk.StringVar()
        
        self.setup_ui()
        
    def setup_ui(self):
        # Frame principal
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configurações
        config_frame = ttk.LabelFrame(main_frame, text="Configurações", padding="10")
        config_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # Caminho do repositório
        ttk.Label(config_frame, text="Repositório:").grid(row=0, column=0, sticky=tk.W, pady=2)
        ttk.Entry(config_frame, textvariable=self.repo_path, width=50).grid(row=0, column=1, padx=(5, 5), pady=2)
        ttk.Button(config_frame, text="Procurar", command=self.browse_folder).grid(row=0, column=2, pady=2)
        
        # Branch base
        ttk.Label(config_frame, text="Branch base:").grid(row=1, column=0, sticky=tk.W, pady=2)
        ttk.Entry(config_frame, textvariable=self.base_branch, width=20).grid(row=1, column=1, sticky=tk.W, padx=(5, 0), pady=2)
        
        # Extensões
        ttk.Label(config_frame, text="Extensões (separadas por vírgula):").grid(row=2, column=0, sticky=tk.W, pady=2)
        ttk.Entry(config_frame, textvariable=self.extensions, width=30).grid(row=2, column=1, sticky=tk.W, padx=(5, 0), pady=2)
        
        # Botões
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=1, column=0, columnspan=2, pady=10)
        
        ttk.Button(button_frame, text="Verificar Mudanças", command=self.check_changes).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Limpar", command=self.clear_results).pack(side=tk.LEFT)
        
        # Área de resultados
        results_frame = ttk.LabelFrame(main_frame, text="Resultados", padding="10")
        results_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(10, 0))
        
        self.results_text = scrolledtext.ScrolledText(results_frame, width=80, height=25)
        self.results_text.pack(fill=tk.BOTH, expand=True)
        
        # Configurar redimensionamento
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(2, weight=1)
        
    def browse_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            self.repo_path.set(folder)
    
    def clear_results(self):
        self.results_text.delete(1.0, tk.END)
    
    def check_changes(self):
        if not self.repo_path.get():
            messagebox.showerror("Erro", "Selecione um repositório")
            return
            
        # Executar em thread separada para não travar a interface
        thread = threading.Thread(target=self.run_git_diff)
        thread.daemon = True
        thread.start()
    
    def run_git_diff(self):
        try:
            repo_path = self.repo_path.get()
            base_branch = self.base_branch.get() or "master"
            extensions = [ext.strip() for ext in self.extensions.get().split(",") if ext.strip()]
            
            # Verificar se é repositório Git
            if not self.is_git_repo(repo_path):
                self.root.after(0, lambda: messagebox.showerror("Erro", "Não é um repositório Git válido"))
                return
            
            # Obter branch atual
            current_branch = self.get_current_branch(repo_path)
            
            # Obter arquivos alterados
            changed_files = self.get_changed_files(base_branch, repo_path)
            
            # Filtrar por extensão se necessário
            if extensions:
                filtered_files = self.filter_files_by_extension(changed_files, extensions)
            else:
                filtered_files = changed_files
            
            # Preparar resultado
            result = f"Repositório: {repo_path}\n"
            result += f"Branch atual: {current_branch}\n"
            result += f"Branch base: {base_branch}\n"
            
            if extensions:
                result += f"Filtro de extensões: {', '.join(extensions)}\n"
            
            result += "\n"
            
            if filtered_files:
                result += f"Arquivos alterados ({len(filtered_files)} no total):\n"
                for file in sorted(filtered_files):
                    result += f"{file}\n"
            else:
                result += f"Nenhum arquivo alterado em comparação com '{base_branch}'\n"
            
            # Atualizar interface na thread principal
            self.root.after(0, lambda: self.update_results(result))
            
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Erro", f"Erro ao executar: {str(e)}"))
    
    def update_results(self, text):
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(1.0, text)
    
    def get_changed_files(self, base_branch, repo_path):
        try:
            result = subprocess.run(
                ["git", "diff", "--name-only", base_branch],
                capture_output=True,
                text=True,
                check=True,
                cwd=repo_path
            )
            return [file for file in result.stdout.split('\n') if file.strip()]
        except subprocess.CalledProcessError:
            return []
    
    def get_current_branch(self, repo_path):
        try:
            result = subprocess.run(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                capture_output=True,
                text=True,
                check=True,
                cwd=repo_path
            )
            return result.stdout.strip()
        except:
            return "unknown-branch"
    
    def is_git_repo(self, path):
        try:
            result = subprocess.run(
                ["git", "rev-parse", "--is-inside-work-tree"],
                capture_output=True,
                text=True,
                check=False,
                cwd=path
            )
            return result.returncode == 0 and result.stdout.strip() == "true"
        except:
            return False
    
    def filter_files_by_extension(self, files, extensions):
        normalized_extensions = [ext if ext.startswith(".") else f".{ext}" for ext in extensions]
        return [file for file in files if any(file.lower().endswith(ext.lower()) for ext in normalized_extensions)]

if __name__ == "__main__":
    root = tk.Tk()
    app = GitDiffGUI(root)
    root.mainloop()