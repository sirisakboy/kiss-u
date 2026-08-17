#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Graph ECU Skill
ทักษะวาดกราฟสำหรับแสดงข้อมูล ECU แบบ Real-time
Supports: Line Chart, Bar Chart, Multi-axis, Real-time updates
"""

import os
import time
from datetime import datetime
from collections import deque

try:
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    print("⚠️ matplotlib not available - using fallback canvas mode")


class GraphECUSkill:
    """Skill: Draw real-time graphs for ECU data"""
    
    def __init__(self, max_points=100):
        self.max_points = max_points
        self.graph_count = 0
        self.last_graph = None
        self.data_buffers = {}
        self.graph_configs = {}
        
        # Initialize data buffers for common ECU parameters
        self._init_buffers()
    
    def _init_buffers(self):
        """Initialize data buffers for ECU parameters"""
        parameters = [
            'rpm', 'afr', 'tps', 'ect', 'map', 'battery',
            'timing', 'inj_width', 'fuel_trim', 'o2_sensor'
        ]
        
        for param in parameters:
            self.data_buffers[param] = deque(maxlen=self.max_points)
            self.graph_configs[param] = {
                'color': self._get_param_color(param),
                'min': self._get_param_min(param),
                'max': self._get_param_max(param),
                'unit': self._get_param_unit(param),
                'visible': True
            }
    
    def _get_param_color(self, param):
        """Get color for parameter"""
        colors = {
            'rpm': '#00D4FF',      # Cyan
            'afr': '#00E676',      # Green
            'tps': '#FFB74D',      # Amber
            'ect': '#EF5350',      # Red
            'map': '#AB47BC',      # Purple
            'battery': '#42A5F5',  # Blue
            'timing': '#FFA726',   # Orange
            'inj_width': '#EC407A',# Pink
            'fuel_trim': '#66BB6A',# Light Green
            'o2_sensor': '#42A5F5' # Blue
        }
        return colors.get(param, '#FFFFFF')
    
    def _get_param_min(self, param):
        """Get minimum value for parameter"""
        mins = {
            'rpm': 0,
            'afr': 10,
            'tps': 0,
            'ect': 0,
            'map': 20,
            'battery': 10,
            'timing': 0,
            'inj_width': 0,
            'fuel_trim': -25,
            'o2_sensor': 0
        }
        return mins.get(param, 0)
    
    def _get_param_max(self, param):
        """Get maximum value for parameter"""
        maxs = {
            'rpm': 12000,
            'afr': 20,
            'tps': 100,
            'ect': 120,
            'map': 120,
            'battery': 16,
            'timing': 60,
            'inj_width': 20,
            'fuel_trim': 25,
            'o2_sensor': 1000
        }
        return maxs.get(param, 100)
    
    def _get_param_unit(self, param):
        """Get unit for parameter"""
        units = {
            'rpm': 'rpm',
            'afr': 'AFR',
            'tps': '%',
            'ect': '°C',
            'map': 'kPa',
            'battery': 'V',
            'timing': '°BTDC',
            'inj_width': 'ms',
            'fuel_trim': '%',
            'o2_sensor': 'mV'
        }
        return units.get(param, '')
    
    def add_data(self, param, value, timestamp=None):
        """
        Add data point to buffer
        
        Args:
            param: Parameter name (rpm, afr, tps, etc.)
            value: Value to add
            timestamp: Timestamp (default: now)
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        if param not in self.data_buffers:
            self.data_buffers[param] = deque(maxlen=self.max_points)
        
        self.data_buffers[param].append({
            'timestamp': timestamp,
            'value': value
        })
    
    def add_live_data(self, live_data_dict):
        """
        Add multiple live data points
        
        Args:
            live_data_dict: Dict of {param: value}
        """
        timestamp = datetime.now()
        
        for param, value in live_data_dict.items():
            self.add_data(param, value, timestamp)
    
    def create_graph(self, params=None, title="Live Graph", width=800, height=400):
        """
        Create graph with specified parameters
        
        Args:
            params: List of parameters to show (default: ['rpm', 'afr'])
            title: Graph title
            width: Width in pixels
            height: Height in pixels
        
        Returns:
            Figure: Matplotlib figure object
        """
        if not MATPLOTLIB_AVAILABLE:
            return self._create_fallback_graph(params, title, width, height)
        
        if params is None:
            params = ['rpm', 'afr']
        
        # Create figure
        fig, ax = plt.subplots(figsize=(width/100, height/100), dpi=100)
        fig.suptitle(title, fontsize=12, fontweight='bold')
        
        # Plot each parameter
        for param in params:
            if param not in self.data_buffers or not self.graph_configs[param]['visible']:
                continue
            
            data = list(self.data_buffers[param])
            if len(data) == 0:
                continue
            
            # Extract values and timestamps
            values = [d['value'] for d in data]
            times = list(range(len(values)))
            
            # Plot line
            color = self.graph_configs[param]['color']
            ax.plot(times, values, label=f"{param.upper()} ({self._get_param_unit(param)})", 
                   color=color, linewidth=1.5, alpha=0.8)
            
            # Fill area under line
            ax.fill_between(times, values, alpha=0.1, color=color)
        
        # Configure axes
        ax.set_xlabel('Time (samples)')
        ax.set_ylabel('Value')
        ax.legend(loc='upper right')
        ax.grid(True, alpha=0.3)
        
        # Auto-scale Y axis
        all_values = []
        for param in params:
            if param in self.data_buffers and len(self.data_buffers[param]) > 0:
                all_values.extend([d['value'] for d in self.data_buffers[param]])
        
        if all_values:
            y_min = min(all_values) * 0.95
            y_max = max(all_values) * 1.05
            ax.set_ylim(y_min, y_max)
        
        self.last_graph = {
            'timestamp': datetime.now().isoformat(),
            'type': 'line',
            'params': params,
            'title': title,
            'figure': fig
        }
        
        self.graph_count += 1
        
        return fig
    
    def _create_fallback_graph(self, params, title, width, height):
        """Create fallback graph using tkinter canvas"""
        # Return configuration for tkinter canvas drawing
        return {
            'type': 'fallback',
            'params': params,
            'title': title,
            'width': width,
            'height': height,
            'data': {param: list(self.data_buffers.get(param, [])) for param in params}
        }
    
    def create_multi_axis_graph(self, primary_params, secondary_params, title="Multi-Axis Graph"):
        """
        Create graph with dual Y-axis
        
        Args:
            primary_params: Parameters for left Y-axis
            secondary_params: Parameters for right Y-axis
            title: Graph title
        
        Returns:
            Figure: Matplotlib figure object
        """
        if not MATPLOTLIB_AVAILABLE:
            return None
        
        fig, ax1 = plt.subplots(figsize=(8, 6))
        fig.suptitle(title, fontsize=12, fontweight='bold')
        
        # Primary Y-axis (left)
        color1 = '#00D4FF'
        for param in primary_params:
            if param not in self.data_buffers:
                continue
            
            data = list(self.data_buffers[param])
            values = [d['value'] for d in data]
            ax1.plot(range(len(values)), values, label=param.upper(), color=color1, linewidth=1.5)
        
        ax1.set_xlabel('Time (samples)')
        ax1.set_ylabel('Primary', color=color1)
        ax1.tick_params(axis='y', labelcolor=color1)
        ax1.grid(True, alpha=0.3)
        
        # Secondary Y-axis (right)
        ax2 = ax1.twinx()
        color2 = '#00E676'
        for param in secondary_params:
            if param not in self.data_buffers:
                continue
            
            data = list(self.data_buffers[param])
            values = [d['value'] for d in data]
            ax2.plot(range(len(values)), values, label=param.upper(), color=color2, linewidth=1.5, linestyle='--')
        
        ax2.set_ylabel('Secondary', color=color2)
        ax2.tick_params(axis='y', labelcolor=color2)
        
        # Combined legend
        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax2.get_legend_handles_labels()
        ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper right')
        
        self.last_graph = {
            'timestamp': datetime.now().isoformat(),
            'type': 'multi_axis',
            'primary': primary_params,
            'secondary': secondary_params,
            'title': title,
            'figure': fig
        }
        
        self.graph_count += 1
        
        return fig
    
    def create_bar_graph(self, params=None, title="Bar Graph"):
        """
        Create bar graph for current values
        
        Args:
            params: Parameters to show
            title: Graph title
        
        Returns:
            Figure: Matplotlib figure object
        """
        if not MATPLOTLIB_AVAILABLE:
            return None
        
        if params is None:
            params = ['rpm', 'afr', 'tps', 'ect']
        
        fig, ax = plt.subplots(figsize=(8, 6))
        fig.suptitle(title, fontsize=12, fontweight='bold')
        
        # Get latest values
        labels = []
        values = []
        colors = []
        
        for param in params:
            if param in self.data_buffers and len(self.data_buffers[param]) > 0:
                latest = self.data_buffers[param][-1]['value']
                labels.append(f"{param.upper()}\n({self._get_param_unit(param)})")
                values.append(latest)
                colors.append(self.graph_configs[param]['color'])
        
        # Create bars
        bars = ax.bar(range(len(labels)), values, color=colors, alpha=0.7)
        
        # Add value labels on bars
        for i, (bar, value) in enumerate(zip(bars, values)):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                   f'{value:.1f}', ha='center', va='bottom', fontsize=9)
        
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels)
        ax.set_ylabel('Value')
        ax.grid(True, alpha=0.3, axis='y')
        
        # Rotate labels if too many
        if len(labels) > 4:
            plt.setp(ax.get_xticklabels(), rotation=45, ha='right')
        
        plt.tight_layout()
        
        self.last_graph = {
            'timestamp': datetime.now().isoformat(),
            'type': 'bar',
            'params': params,
            'title': title,
            'figure': fig
        }
        
        self.graph_count += 1
        
        return fig
    
    def clear_buffers(self, params=None):
        """
        Clear data buffers
        
        Args:
            params: Specific parameters to clear (default: all)
        """
        if params is None:
            params = list(self.data_buffers.keys())
        
        for param in params:
            if param in self.data_buffers:
                self.data_buffers[param].clear()
        
        print(f"✓ Cleared buffers for: {', '.join(params)}")
    
    def export_graph(self, file_path, params=None, format='png', dpi=150):
        """
        Export graph to file
        
        Args:
            file_path: Output file path
            params: Parameters to include
            format: File format (png, pdf, svg)
            dpi: Resolution
        
        Returns:
            bool: True if successful
        """
        if not MATPLOTLIB_AVAILABLE:
            print("✗ matplotlib not available")
            return False
        
        fig = self.create_graph(params)
        
        if fig:
            try:
                fig.savefig(file_path, format=format, dpi=dpi, bbox_inches='tight')
                plt.close(fig)
                print(f"✓ Graph exported to: {file_path}")
                return True
            except Exception as e:
                print(f"✗ Export failed: {e}")
                return False
        
        return False
    
    def export_data(self, file_path, params=None, format='csv'):
        """
        Export data to file
        
        Args:
            file_path: Output file path
            params: Parameters to export
            format: File format (csv, json)
        
        Returns:
            bool: True if successful
        """
        if params is None:
            params = list(self.data_buffers.keys())
        
        try:
            if format == 'csv':
                with open(file_path, 'w') as f:
                    # Header
                    f.write("timestamp," + ",".join(params) + "\n")
                    
                    # Find max length
                    max_len = max(len(self.data_buffers.get(p, [])) for p in params)
                    
                    # Write data
                    for i in range(max_len):
                        row = []
                        for param in params:
                            if param in self.data_buffers and i < len(self.data_buffers[param]):
                                row.append(str(self.data_buffers[param][i]['value']))
                            else:
                                row.append("")
                        f.write(f"{i}," + ",".join(row) + "\n")
                
                print(f"✓ Data exported to: {file_path}")
                return True
            
            elif format == 'json':
                import json
                data = {}
                for param in params:
                    if param in self.data_buffers:
                        data[param] = [
                            {
                                'timestamp': d['timestamp'].isoformat(),
                                'value': d['value']
                            }
                            for d in self.data_buffers[param]
                        ]
                
                with open(file_path, 'w') as f:
                    json.dump(data, f, indent=2)
                
                print(f"✓ Data exported to: {file_path}")
                return True
        
        except Exception as e:
            print(f"✗ Export failed: {e}")
            return False
    
    def get_statistics(self):
        """Get graph statistics"""
        return {
            'graph_count': self.graph_count,
            'last_graph': self.last_graph['timestamp'] if self.last_graph else None,
            'last_type': self.last_graph['type'] if self.last_graph else None,
            'buffers_active': len([p for p in self.data_buffers if len(self.data_buffers[p]) > 0]),
            'max_points': self.max_points,
            'matplotlib': MATPLOTLIB_AVAILABLE
        }
