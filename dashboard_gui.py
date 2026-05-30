# -*- coding: utf-8 -*-
"""
╔═══════════════════════════════════════════════════════════════════════════════╗
║  🖥️ DASHBOARD GUI - INTERFAZ GRÁFICA DEL ECOSISTEMA QUANT                    ║
╚═══════════════════════════════════════════════════════════════════════════════╝

Dashboard interactivo con GUI (Graphical User Interface) usando tkinter
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from typing import Dict, List, Any
import threading
import json
import subprocess
import os
from pathlib import Path

from config import ECOSYSTEM, PATHS, MODULES_ENABLED, SCHEDULE, JSON_FILES
from logger_quant import log


class DashboardGUI:
    """Dashboard gráfico para monitoreo del ecosistema QUANT."""
    
    def __init__(self, root):
        self.root = root
        self.ecosystem = ECOSYSTEM
        self.module_status = self._init_module_status()
        self.last_update = datetime.now()
        
        # Configurar ventana
        self.root.title(f"{self.ecosystem['name']} v{self.ecosystem['version']} - Dashboard")
        self.root.geometry("1400x900")
        self.root.configure(bg='#1e1e1e')
        
        # Colores
        self.colors = {
            'bg_dark': '#1e1e1e',
            'bg_darker': '#252526',
            'bg_light': '#3e3e42',
            'text': '#e0e0e0',
            'text_bright': '#ffffff',
            'green': '#4ec9b0',
            'red': '#f48771',
            'yellow': '#dcdcaa',
            'blue': '#569cd6',
            'cyan': '#4ec9b0',
            'magenta': '#c586c0',
        }
        
        # Mapeo de módulos a scripts
        self.module_scripts = {
            '00_calibrador': '00_calibrador_matinal.py',
            '01_master_semanal': '01_master_semanal.py',
            '02_master_intradiario': '02_master_intradiario.py',
            '03_master_cierres': '03_master_cierres.py',
            '04_master_screeners': '04_master_screeners.py',
            '05_monitor_tactico': '05_monitor_tactico.py',
        }
        
        # Estilos
        self._setup_styles()
        
        # Crear interfaz
        self._create_widgets()
        
        # Actualizar datos en tiempo real
        self.update_dashboard()
    
    def _init_module_status(self) -> Dict[str, Dict[str, Any]]:
        """Inicializa estado de todos los módulos."""
        status = {}
        for module, enabled in MODULES_ENABLED.items():
            status[module] = {
                'enabled': enabled,
                'status': 'IDLE',
                'last_run': None,
                'duration': 0,
                'result': 'pending',
                'health': 'OK',
            }
        return status
    
    def _setup_styles(self):
        """Configura estilos de ttk."""
        style = ttk.Style()
        style.theme_use('clam')
        
        # Configurar colores del tema
        style.configure('TFrame', background=self.colors['bg_dark'])
        style.configure('TLabel', background=self.colors['bg_dark'], foreground=self.colors['text'])
        style.configure('TButton', background=self.colors['bg_light'], foreground=self.colors['text'])
        style.configure('Title.TLabel', background=self.colors['bg_dark'], 
                       foreground=self.colors['cyan'], font=('Arial', 16, 'bold'))
        style.configure('Subtitle.TLabel', background=self.colors['bg_dark'], 
                       foreground=self.colors['yellow'], font=('Arial', 12, 'bold'))
        style.configure('Header.TLabel', background=self.colors['bg_light'], 
                       foreground=self.colors['text_bright'], font=('Arial', 10, 'bold'))
    
    def _create_widgets(self):
        """Crea los widgets de la interfaz."""
        # Frame principal
        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # ========== ENCABEZADO ==========
        self._create_header(main_frame)
        
        # ========== CONTENIDO PRINCIPAL ==========
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        
        # Panel izquierdo (Módulos)
        left_panel = ttk.Frame(content_frame)
        left_panel.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))
        
        self._create_modules_section(left_panel)
        
        # Panel derecho (Métricas + Información)
        right_panel = ttk.Frame(content_frame)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(5, 0))
        
        self._create_metrics_section(right_panel)
        self._create_schedule_section(right_panel)
        
        # ========== PIE DE PÁGINA ==========
        self._create_footer(main_frame)
    
    def _create_header(self, parent):
        """Crea el encabezado del dashboard."""
        header_frame = ttk.Frame(parent, relief=tk.SUNKEN, borderwidth=2)
        header_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Título
        title_label = ttk.Label(
            header_frame,
            text=f"🖥️ {self.ecosystem['name']} v{self.ecosystem['version']}",
            style='Title.TLabel'
        )
        title_label.pack(pady=10)
        
        # Info rápida
        info_frame = ttk.Frame(header_frame)
        info_frame.pack(fill=tk.X, padx=10, pady=5)
        
        info_text = f"🚀 Ticker: {self.ecosystem['primary_ticker']} | 🏢 Broker: {self.ecosystem['default_broker']}"
        info_label = ttk.Label(header_frame, text=info_text)
        info_label.pack()
        
        self.time_label = ttk.Label(header_frame, text="")
        self.time_label.pack()
    
    def _create_modules_section(self, parent):
        """Crea la sección de módulos."""
        section_frame = ttk.LabelFrame(parent, text="📦 MÓDULOS DEL ECOSISTEMA")
        section_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Canvas con scrollbar
        canvas = tk.Canvas(section_frame, bg=self.colors['bg_darker'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(section_frame, orient=tk.VERTICAL, command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Módulos
        modules_list = [
            ('00_calibrador', '⚙️ Calibración Matinal', 'Inicializa parámetros diarios'),
            ('01_master_semanal', '📊 Master Semanal', 'Análisis estratégico semanal'),
            ('02_master_intradiario', '🕒 Master Intradiario', 'Análisis de alta frecuencia'),
            ('03_master_cierres', '🎯 Master Cierres', 'Mapeo probabilístico CLV'),
            ('04_master_screeners', '🔍 Master Screeners', 'Identificación pares/oportunidades'),
            ('05_monitor_tactico', '📡 Monitor Táctico', 'Monitoreo en tiempo real'),
        ]
        
        self.module_frames = {}
        
        for key, emoji_name, desc in modules_list:
            module_frame = self._create_module_item(scrollable_frame, key, emoji_name, desc)
            module_frame.pack(fill=tk.X, padx=5, pady=5)
            self.module_frames[key] = module_frame
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def _create_module_item(self, parent, key, name, description):
        """Crea un item de módulo."""
        frame = ttk.Frame(parent, relief=tk.RAISED, borderwidth=1)
        
        # Nombre del módulo
        name_label = ttk.Label(frame, text=name, style='Subtitle.TLabel')
        name_label.pack(anchor=tk.W, padx=10, pady=(8, 2))
        
        # Estado
        status = self.module_status.get(key, {})
        enabled = status.get('enabled', False)
        health = status.get('health', 'ERROR')
        
        state_frame = ttk.Frame(frame)
        state_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Habilitado/Deshabilitado
        enabled_text = "✓ HABILITADO" if enabled else "✗ DESHABILITADO"
        enabled_color = self.colors['green'] if enabled else self.colors['red']
        
        enabled_label = tk.Label(state_frame, text=enabled_text, 
                                fg=enabled_color, bg=self.colors['bg_dark'],
                                font=('Arial', 9))
        enabled_label.pack(side=tk.LEFT, padx=5)
        
        # Health status
        health_color = self.colors['green'] if health == 'OK' else self.colors['red']
        health_label = tk.Label(state_frame, text=f"🟢 {health}", 
                               fg=health_color, bg=self.colors['bg_dark'],
                               font=('Arial', 9))
        health_label.pack(side=tk.LEFT, padx=5)
        
        # Estado de ejecución
        status_text = self.module_status[key].get('status', 'IDLE')
        status_icon = {
            'IDLE': '⏸️',
            'RUNNING': '🔄',
            'COMPLETED': '✓',
            'ERROR': '❌',
            'TIMEOUT': '⏱️'
        }.get(status_text, '❓')
        
        status_display = tk.Label(state_frame, text=f"{status_icon} {status_text}", 
                                 fg=self.colors['cyan'], bg=self.colors['bg_dark'],
                                 font=('Arial', 8, 'bold'))
        status_display.pack(side=tk.LEFT, padx=5)
        
        # Botón de ejecución
        exec_btn = ttk.Button(state_frame, text="▶️ Ejecutar", 
                             command=lambda: self.execute_module(key))
        exec_btn.pack(side=tk.RIGHT, padx=5)
        
        # Descripción
        desc_label = tk.Label(frame, text=f"  └─ {description}", 
                             fg=self.colors['text'], bg=self.colors['bg_dark'],
                             font=('Arial', 8, 'italic'), justify=tk.LEFT)
        desc_label.pack(anchor=tk.W, padx=10, pady=(0, 8))
        
        # Guardar referencia para actualizar
        if not hasattr(self, 'module_display_frames'):
            self.module_display_frames = {}
        self.module_display_frames[key] = {
            'status_label': status_display,
            'health_label': health_label,
        }
        
        return frame
    
    def _create_metrics_section(self, parent):
        """Crea la sección de métricas."""
        section_frame = ttk.LabelFrame(parent, text="📈 ESTADO ACTUAL")
        section_frame.pack(fill=tk.BOTH, expand=False, pady=(0, 10))
        
        metrics = [
            ('Módulos Activos', f"{sum(1 for m in self.module_status.values() if m['enabled'])}/{len(self.module_status)}", '🟢'),
            ('Ejecuciones Hoy', '0', '📊'),
            ('Tasa de Éxito', '100%', '✓'),
            ('Última Actualización', self.last_update.strftime('%H:%M:%S'), '⏰'),
        ]
        
        for label, value, emoji in metrics:
            metric_frame = ttk.Frame(section_frame)
            metric_frame.pack(fill=tk.X, padx=10, pady=5)
            
            label_text = ttk.Label(metric_frame, text=f"{emoji} {label}:")
            label_text.pack(side=tk.LEFT, padx=5)
            
            value_label = tk.Label(metric_frame, text=value, 
                                  fg=self.colors['cyan'], bg=self.colors['bg_dark'],
                                  font=('Arial', 10, 'bold'))
            value_label.pack(side=tk.RIGHT, padx=5)
    
    def _create_schedule_section(self, parent):
        """Crea la sección de calendario."""
        section_frame = ttk.LabelFrame(parent, text="📅 CALENDARIO DE EJECUCIONES")
        section_frame.pack(fill=tk.BOTH, expand=True)
        
        # Canvas con scrollbar
        canvas = tk.Canvas(section_frame, bg=self.colors['bg_darker'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(section_frame, orient=tk.VERTICAL, command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Mapeo de módulos para mostrar en el calendario
        schedule_display = {
            'calibrador_matinal': ('00_calibrador', '06:00'),
            'master_semanal': ('01_master_semanal', '16:00'),
            'master_intradiario': ('02_master_intradiario', '09:00'),
            'master_cierres': ('03_master_cierres', '17:00'),
            'screeners': ('04_master_screeners', '19:00'),
            'monitor_tactico': ('05_monitor_tactico', 'market_hours'),
        }
        
        # Items del calendario
        for schedule_key, (module_key, time_sched) in schedule_display.items():
            enabled = MODULES_ENABLED.get(module_key, False)
            
            item_frame = ttk.Frame(scrollable_frame)
            item_frame.pack(fill=tk.X, padx=5, pady=3)
            
            status_icon = "🟢" if enabled else "🔴"
            status_color = self.colors['green'] if enabled else self.colors['red']
            
            icon_label = tk.Label(item_frame, text=status_icon, 
                                 bg=self.colors['bg_darker'], font=('Arial', 10))
            icon_label.pack(side=tk.LEFT, padx=5)
            
            module_label = tk.Label(item_frame, text=schedule_key, 
                                   bg=self.colors['bg_darker'], fg=self.colors['text'],
                                   width=25, justify=tk.LEFT, font=('Arial', 9))
            module_label.pack(side=tk.LEFT, padx=5)
            
            arrow_label = tk.Label(item_frame, text="→", 
                                  bg=self.colors['bg_darker'], fg=self.colors['cyan'],
                                  font=('Arial', 9))
            arrow_label.pack(side=tk.LEFT, padx=5)
            
            time_label = tk.Label(item_frame, text=time_sched, 
                                 bg=self.colors['bg_darker'], fg=self.colors['yellow'],
                                 width=15, justify=tk.LEFT, font=('Arial', 9, 'bold'))
            time_label.pack(side=tk.LEFT, padx=5)
            
            status_label = tk.Label(item_frame, text="PROGRAMADO" if enabled else "DESHABILITADO",
                                   bg=self.colors['bg_darker'], fg=status_color,
                                   font=('Arial', 8))
            status_label.pack(side=tk.RIGHT, padx=5)
        
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def _create_footer(self, parent):
        """Crea el pie de página."""
        footer_frame = ttk.Frame(parent, relief=tk.RAISED, borderwidth=1)
        footer_frame.pack(fill=tk.X, pady=(10, 0))
        
        # Botones
        button_frame = ttk.Frame(footer_frame)
        button_frame.pack(padx=10, pady=8)
        
        refresh_btn = ttk.Button(button_frame, text="🔄 Actualizar", command=self.update_dashboard)
        refresh_btn.pack(side=tk.LEFT, padx=5)
        
        exit_btn = ttk.Button(button_frame, text="❌ Salir", command=self.root.quit)
        exit_btn.pack(side=tk.LEFT, padx=5)
        
        # Estado
        status_text = "✓ Sistema en línea"
        status_label = tk.Label(footer_frame, text=status_text, 
                               fg=self.colors['green'], bg=self.colors['bg_dark'],
                               font=('Arial', 9))
        status_label.pack(side=tk.RIGHT, padx=10, pady=8)
    
    def execute_module(self, module_key):
        """Ejecuta un módulo en un thread separado."""
        script_name = self.module_scripts.get(module_key)
        
        if not script_name:
            messagebox.showerror("Error", f"Módulo no encontrado: {module_key}")
            return
        
        # Obtener ruta del script
        script_path = Path.cwd() / script_name
        
        if not script_path.exists():
            messagebox.showerror("Error", f"Script no encontrado: {script_path}")
            return
        
        # Ejecutar en un thread separado
        thread = threading.Thread(target=self._run_module_thread, args=(module_key, script_path))
        thread.daemon = True
        thread.start()
    
    def _run_module_thread(self, module_key, script_path):
        """Ejecuta el módulo en un thread."""
        try:
            # Cambiar status a RUNNING
            self.module_status[module_key]['status'] = 'RUNNING'
            
            # Ejecutar el script usando Python
            result = subprocess.run(
                ['python', str(script_path)],
                capture_output=True,
                text=True,
                timeout=300,
                cwd=Path.cwd()
            )
            
            if result.returncode == 0:
                self.module_status[module_key]['status'] = 'COMPLETED'
                self.module_status[module_key]['health'] = 'OK'
                messagebox.showinfo("✓ Éxito", f"Módulo {module_key} ejecutado correctamente")
            else:
                self.module_status[module_key]['status'] = 'ERROR'
                self.module_status[module_key]['health'] = 'ERROR'
                error_msg = result.stderr if result.stderr else "Error desconocido"
                messagebox.showerror("❌ Error", f"Error al ejecutar {module_key}:\n\n{error_msg[:500]}")
        
        except subprocess.TimeoutExpired:
            self.module_status[module_key]['status'] = 'TIMEOUT'
            self.module_status[module_key]['health'] = 'ERROR'
            messagebox.showerror("⏱️ Timeout", f"El módulo {module_key} tardó demasiado tiempo")
        
        except Exception as e:
            self.module_status[module_key]['status'] = 'ERROR'
            self.module_status[module_key]['health'] = 'ERROR'
            messagebox.showerror("❌ Excepción", f"Error: {str(e)}")
    
    def update_dashboard(self):
        """Actualiza los datos del dashboard."""
        self.last_update = datetime.now()
        self.time_label.config(text=self.last_update.strftime('%Y-%m-%d %H:%M:%S'))
        
        # Actualizar estado de módulos en la interfaz
        if hasattr(self, 'module_display_frames'):
            for key, frames in self.module_display_frames.items():
                status = self.module_status[key]
                status_text = status.get('status', 'IDLE')
                health = status.get('health', 'ERROR')
                
                # Actualizar icono de estado
                status_icon = {
                    'IDLE': '⏸️',
                    'RUNNING': '🔄',
                    'COMPLETED': '✓',
                    'ERROR': '❌',
                    'TIMEOUT': '⏱️'
                }.get(status_text, '❓')
                
                frames['status_label'].config(text=f"{status_icon} {status_text}")
                
                # Actualizar health
                health_color = self.colors['green'] if health == 'OK' else self.colors['red']
                frames['health_label'].config(text=f"🟢 {health}", foreground=health_color)
        
        # Actualizar cada 2 segundos
        self.root.after(2000, self.update_dashboard)


def main():
    """Función principal."""
    root = tk.Tk()
    app = DashboardGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
