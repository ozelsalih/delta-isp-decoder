#!/usr/bin/env python3
"""
ISP Password Finder - Tkinter GUI Application

Extracts ISP project files using UnZip.exe and parses them to display
password and security information.
"""

import os
import sys
import subprocess
import time
import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox
from pathlib import Path
from typing import Dict, Set, Optional


# Configuration - Handle both development and PyInstaller bundled mode
if getattr(sys, 'frozen', False):
    # Running as a PyInstaller bundle
    BASE_PATH = Path(sys._MEIPASS)
else:
    # Running in development mode
    BASE_PATH = Path(__file__).parent

UNZIP_EXE_PATH = BASE_PATH / "resources" / "UnZip.exe"
UNZIP_DIR = UNZIP_EXE_PATH.parent


class ISPPasswordFinder:
    """Main application class for ISP Password Finder GUI."""
    
    def __init__(self, root: tk.Tk):
        """Initialize the GUI application."""
        self.root = root
        self.root.title("ISP Password Finder")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        self.isp_file_path: Optional[Path] = None
        
        self._setup_gui()
    
    def _setup_gui(self):
        """Create and layout GUI components."""
        # Title/Header
        header_frame = tk.Frame(self.root, bg="#2c3e50", padx=10, pady=15)
        header_frame.pack(fill=tk.X)
        
        title_label = tk.Label(
            header_frame,
            text="ISP Password Finder",
            font=("Arial", 16, "bold"),
            bg="#2c3e50",
            fg="white"
        )
        title_label.pack()
        
        subtitle_label = tk.Label(
            header_frame,
            text="Extract passwords and information from ISP project files",
            font=("Arial", 9),
            bg="#2c3e50",
            fg="#ecf0f1"
        )
        subtitle_label.pack()
        
        # File selection frame
        file_frame = tk.LabelFrame(
            self.root,
            text=" ISP File Selection ",
            font=("Arial", 10, "bold"),
            padx=15,
            pady=12,
            relief=tk.RAISED,
            borderwidth=2
        )
        file_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(
            file_frame,
            text="File:",
            font=("Arial", 10)
        ).pack(side=tk.LEFT, padx=5)
        
        self.file_label = tk.Label(
            file_frame, 
            text="No file selected",
            relief=tk.SUNKEN,
            anchor=tk.W,
            padx=8,
            pady=6,
            bg="white",
            font=("Consolas", 9)
        )
        self.file_label.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        tk.Button(
            file_frame,
            text="Browse...",
            command=self.select_isp_file,
            font=("Arial", 10),
            padx=15,
            pady=5
        ).pack(side=tk.LEFT, padx=5)
        
        # Extract button
        button_frame = tk.Frame(self.root, padx=10, pady=8)
        button_frame.pack(fill=tk.X)
        
        self.extract_button = tk.Button(
            button_frame,
            text="🔓 Extract + Scan",
            command=self.extract_and_scan,
            state=tk.DISABLED,
            font=("Arial", 12, "bold"),
            bg="#3498db",
            fg="white",
            activebackground="#2980b9",
            activeforeground="white",
            padx=20,
            pady=10,
            relief=tk.RAISED,
            borderwidth=2,
            cursor="hand2"
        )
        self.extract_button.pack(pady=5)
        
        # Results text area
        results_frame = tk.LabelFrame(
            self.root,
            text=" Results ",
            font=("Arial", 10, "bold"),
            padx=10,
            pady=10,
            relief=tk.RAISED,
            borderwidth=2
        )
        results_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        
        self.results_text = scrolledtext.ScrolledText(
            results_frame,
            wrap=tk.WORD,
            state=tk.DISABLED,
            font=("Consolas", 10),
            bg="#f8f9fa",
            fg="#2c3e50",
            padx=10,
            pady=10,
            relief=tk.SUNKEN,
            borderwidth=1
        )
        self.results_text.pack(fill=tk.BOTH, expand=True)
    
    def select_isp_file(self):
        """Open file picker to select .isp file."""
        file_path = filedialog.askopenfilename(
            title="Select ISP File",
            filetypes=[("ISP Files", "*.isp"), ("All Files", "*.*")]
        )
        
        if file_path:
            self.isp_file_path = Path(file_path)
            self.file_label.config(text=str(self.isp_file_path))
            self.extract_button.config(state=tk.NORMAL)
    
    def _log_to_console(self, message: str):
        """Log message to console for debugging."""
        print(message)
    
    def _display_result(self, text: str):
        """Display text in the results area."""
        self.results_text.config(state=tk.NORMAL)
        self.results_text.delete(1.0, tk.END)
        self.results_text.insert(1.0, text)
        self.results_text.config(state=tk.DISABLED)
    
    def _append_result(self, text: str):
        """Append text to the results area."""
        self.results_text.config(state=tk.NORMAL)
        self.results_text.insert(tk.END, text)
        self.results_text.config(state=tk.DISABLED)
    
    def create_output_file(self, isp_file: Path) -> Path:
        """
        Create a unique output file path next to the ISP file.
        
        Returns the output file path (UnZip.exe outputs to a single file, not a directory).
        """
        isp_dir = isp_file.parent
        base_name = isp_file.stem
        base_output = isp_dir / f"{base_name}_out.txt"
        
        output_file = base_output
        counter = 1
        
        while output_file.exists():
            output_file = isp_dir / f"{base_name}_out_{counter}.txt"
            counter += 1
        
        # Don't create the file - UnZip.exe will create it
        return output_file
    
    def execute_unzip(self, input_isp: Path, output_file: Path) -> bool:
        """
        Execute UnZip.exe with the specified parameters.
        
        Returns True if execution completed (regardless of return code).
        """
        # Resolve all paths to absolute
        input_isp_abs = input_isp.resolve()
        output_file_abs = output_file.resolve()
        unzip_exe_abs = UNZIP_EXE_PATH.resolve()
        cwd_abs = UNZIP_DIR.resolve()
        
        # Verify UnZip.exe exists
        if not unzip_exe_abs.exists():
            self._display_result(
                f"ERROR: UnZip.exe not found at {unzip_exe_abs}\n"
                f"Please ensure the resources folder is in the correct location."
            )
            return False
        
        # Verify required DLLs exist
        required_dlls = [
            cwd_abs / "DELZIP179.DLL",
            cwd_abs / "ISPProjectUnZipper.dll"
        ]
        missing_dlls = [dll for dll in required_dlls if not dll.exists()]
        if missing_dlls:
            self._log_to_console(f"WARNING: Missing DLLs: {[str(d) for d in missing_dlls]}")
            # Continue anyway - DLLs might be loaded from system PATH
        
        # Build command (use absolute path to UnZip.exe for reliability)
        # cwd is still set to resources/ so DLLs can be found
        # Note: UnZip.exe outputs to a single file, not a directory
        cmd = [
            str(unzip_exe_abs),
            str(input_isp_abs),
            str(output_file_abs),
            "UnZipISPProject"
        ]
        
        # Log for debugging
        self._log_to_console(f"Working directory (cwd): {cwd_abs}")
        self._log_to_console(f"Command: {' '.join(cmd)}")
        
        try:
            # Execute with cwd set to resources directory
            # Ensure PATH includes the resources directory for DLL loading
            env = os.environ.copy()
            resources_path = str(cwd_abs)
            if resources_path not in env.get('PATH', ''):
                env['PATH'] = resources_path + os.pathsep + env.get('PATH', '')
            
            # Try with shell=False first (more secure and matches terminal behavior)
            # Don't capture output to allow GUI apps to show MessageBox dialogs
            result = subprocess.run(
                cmd,
                cwd=str(cwd_abs),
                env=env,  # Use modified environment with PATH
                shell=False,  # Explicitly set to False for security
                capture_output=False,  # Allow GUI dialogs to show
                timeout=60  # 60 second timeout
            )
            
            # Log return code for debugging (but don't rely on it per requirements)
            self._log_to_console(f"Return code: {result.returncode}")
            
            # If return code indicates error, log it but continue anyway
            # (per requirements: return code is unreliable)
            if result.returncode != 0:
                self._log_to_console(
                    f"WARNING: UnZip.exe returned non-zero exit code: {result.returncode}"
                )
            
            # Give a small delay for file system operations to complete
            time.sleep(0.5)
            
            # Always return True here - we'll verify success by checking output directory
            # (Return code is unreliable per requirements)
            return True
            
        except subprocess.TimeoutExpired:
            self._log_to_console("ERROR: UnZip.exe execution timed out")
            return False
        except Exception as e:
            self._log_to_console(f"ERROR: Exception during execution: {e}")
            return False
    
    def verify_extraction(self, output_file: Path) -> bool:
        """
        Verify that the output file was created and contains content.
        
        Returns True if file exists and has content, False otherwise.
        """
        try:
            # Check if file exists
            if not output_file.exists():
                return False
            
            # Check if file has content (not empty)
            return output_file.stat().st_size > 0
            
        except Exception as e:
            self._log_to_console(f"ERROR: Exception checking output file: {e}")
            return False
    
    def read_file_with_encoding(self, file_path: Path) -> Optional[str]:
        """
        Read a file trying multiple encodings.
        
        Returns file content as string, or None if all encodings fail.
        """
        encodings = [
            ('cp1252', 'strict'),
            ('utf-8', 'strict'),
            ('utf-8', 'replace')
        ]
        
        for encoding, errors in encodings:
            try:
                with open(file_path, 'r', encoding=encoding, errors=errors) as f:
                    return f.read()
            except (UnicodeDecodeError, IOError) as e:
                self._log_to_console(
                    f"Failed to read {file_path} with {encoding}/{errors}: {e}"
                )
                continue
        
        return None
    
    def parse_extracted_files(self, output_file: Path) -> Dict[str, any]:
        """
        Parse the extracted text file and extract key-value pairs.
        
        Returns a dictionary with extracted fields.
        """
        extracted_data = {
            'Prj_PLCPwd': None,
            'P_Security': [],  # List of tuples: (program_name, password)
            'Prj_Name': None,
            'Prj_Title': None,
            'Prj_Company': None,
            'Prj_Designer': None,
            'Prj_ISPVer': None,
            'Prj_DT': None,  # Device Type
            'Prj_MT': None,  # Module Type
            'Prj_DevLabel': None,
            'Prj_C_SourceCodeLocked': None,
            'VERSION_CONTROL': None,
            'VERSION_FORSAVE': None,
            'Programs': [],  # List of program names
            'Comments': []  # Project comments
        }
        
        try:
            # Read the output file
            content = self.read_file_with_encoding(output_file)
            
            if content is None:
                self._log_to_console(f"ERROR: Could not read output file: {output_file}")
                return extracted_data
            
            current_program = None
            in_comment = False
            comment_buffer = []
            
            # Parse line by line
            for line in content.splitlines():
                original_line = line
                line = line.strip()
                
                # Skip empty lines
                if not line:
                    continue
                
                # Handle comments
                if line.startswith('(*'):
                    in_comment = True
                    comment_buffer = []
                    if len(line) > 2:
                        comment_text = line[2:].rstrip('*)').strip()
                        if comment_text:
                            comment_buffer.append(comment_text)
                    continue
                
                if in_comment:
                    if line.endswith('*)'):
                        comment_text = line.rstrip('*)').strip()
                        if comment_text:
                            comment_buffer.append(comment_text)
                        if comment_buffer:
                            extracted_data['Comments'].extend(comment_buffer)
                        in_comment = False
                        comment_buffer = []
                    else:
                        comment_buffer.append(line)
                    continue
                
                # Reset program when POU section ends
                if line == '</POU>':
                    current_program = None
                    continue
                
                # Track current program/subroutine
                if 'P_Name=' in line:
                    parts = line.split('=', 1)
                    if len(parts) == 2:
                        current_program = parts[1].strip()
                        if current_program and current_program not in extracted_data['Programs']:
                            extracted_data['Programs'].append(current_program)
                
                # Parse key=value pairs (split on first =)
                if '=' in line:
                    parts = line.split('=', 1)
                    if len(parts) == 2:
                        key = parts[0].strip()
                        value = parts[1].strip()
                        
                        # Extract required fields
                        if key == 'Prj_PLCPwd':
                            extracted_data['Prj_PLCPwd'] = value
                        elif key == 'P_Security':
                            # Store with program name if available
                            if current_program:
                                extracted_data['P_Security'].append((current_program, value))
                            else:
                                extracted_data['P_Security'].append(('Unknown', value))
                        
                        # Extract optional fields (only if not already set)
                        elif key == 'Prj_Name' and extracted_data['Prj_Name'] is None:
                            extracted_data['Prj_Name'] = value
                        elif key == 'Prj_Title' and extracted_data['Prj_Title'] is None:
                            extracted_data['Prj_Title'] = value
                        elif key == 'Prj_Company' and extracted_data['Prj_Company'] is None:
                            extracted_data['Prj_Company'] = value
                        elif key == 'Prj_Designer' and extracted_data['Prj_Designer'] is None:
                            extracted_data['Prj_Designer'] = value
                        elif key == 'Prj_ISPVer' and extracted_data['Prj_ISPVer'] is None:
                            extracted_data['Prj_ISPVer'] = value
                        elif key == 'Prj_DT' and extracted_data['Prj_DT'] is None:
                            extracted_data['Prj_DT'] = value
                        elif key == 'Prj_MT' and extracted_data['Prj_MT'] is None:
                            extracted_data['Prj_MT'] = value
                        elif key == 'Prj_DevLabel' and extracted_data['Prj_DevLabel'] is None:
                            extracted_data['Prj_DevLabel'] = value
                        elif key == 'Prj_C_SourceCodeLocked' and extracted_data['Prj_C_SourceCodeLocked'] is None:
                            extracted_data['Prj_C_SourceCodeLocked'] = value
                        elif key == 'VERSION_CONTROL' and extracted_data['VERSION_CONTROL'] is None:
                            extracted_data['VERSION_CONTROL'] = value
                        elif key == 'VERSION_FORSAVE' and extracted_data['VERSION_FORSAVE'] is None:
                            extracted_data['VERSION_FORSAVE'] = value
        
        except Exception as e:
            self._log_to_console(f"ERROR: Exception during parsing: {e}")
        
        return extracted_data
    
    def format_results(self, data: Dict[str, any], output_file: Path) -> str:
        """
        Format extracted data for display in GUI with verbose output.
        
        Returns formatted string.
        """
        lines = []
        
        # Success header
        has_project_pwd = data['Prj_PLCPwd'] is not None
        has_subroutine_pwds = len(data['P_Security']) > 0
        success = has_project_pwd or has_subroutine_pwds
        
        if success:
            lines.append("╔" + "=" * 78 + "╗")
            lines.append("║" + " " * 20 + "✓ EXTRACTION SUCCESSFUL ✓" + " " * 30 + "║")
            lines.append("╚" + "=" * 78 + "╝")
            lines.append("")
        else:
            lines.append("╔" + "=" * 78 + "╗")
            lines.append("║" + " " * 25 + "⚠ NO PASSWORDS FOUND ⚠" + " " * 25 + "║")
            lines.append("╚" + "=" * 78 + "╝")
            lines.append("")
        
        # File information
        lines.append("📁 EXTRACTION DETAILS")
        lines.append("─" * 80)
        lines.append(f"Output File: {output_file}")
        file_size = output_file.stat().st_size if output_file.exists() else 0
        lines.append(f"File Size: {file_size:,} bytes")
        lines.append("")
        
        # PASSWORDS SECTION (Most Important)
        lines.append("🔐 PASSWORDS")
        lines.append("─" * 80)
        
        # Project Password
        pwd_value = data['Prj_PLCPwd']
        if pwd_value is not None:
            if pwd_value:
                lines.append(f"  Project Password (Prj_PLCPwd): {pwd_value}")
                lines.append("    ✓ Password found and extracted successfully!")
            else:
                lines.append(f"  Project Password (Prj_PLCPwd): (empty - no password set)")
        else:
            lines.append("  Project Password (Prj_PLCPwd): (not found in file)")
        
        lines.append("")
        
        # Subroutine Passwords
        security_list = data['P_Security']
        if security_list:
            # Get unique passwords with their program names
            unique_security = {}
            for prog_name, pwd in security_list:
                if pwd not in unique_security:
                    unique_security[pwd] = []
                unique_security[pwd].append(prog_name)
            
            lines.append(f"  Subroutine Password(s) (P_Security): Found {len(unique_security)} unique password(s)")
            for idx, (pwd, prog_names) in enumerate(sorted(unique_security.items()), 1):
                lines.append(f"    [{idx}] Password: {pwd}")
                if len(prog_names) == 1 and prog_names[0] != 'Unknown':
                    lines.append(f"        Used by: {prog_names[0]}")
                elif len(prog_names) > 1:
                    lines.append(f"        Used by: {', '.join(prog_names)}")
            lines.append("    ✓ Subroutine password(s) found and extracted successfully!")
        else:
            lines.append("  Subroutine Password(s) (P_Security): (none found)")
        
        lines.append("")
        lines.append("")
        
        # PROJECT INFORMATION
        lines.append("📋 PROJECT INFORMATION")
        lines.append("─" * 80)
        
        project_fields = [
            ('Project Name', 'Prj_Name'),
            ('Project Title', 'Prj_Title'),
            ('Company', 'Prj_Company'),
            ('Designer', 'Prj_Designer'),
            ('ISP Version', 'Prj_ISPVer'),
            ('Device Type', 'Prj_DT'),
            ('Module Type', 'Prj_MT'),
            ('Device Label', 'Prj_DevLabel'),
        ]
        
        found_project_info = False
        for display_name, key in project_fields:
            value = data[key]
            if value is not None and value:
                lines.append(f"  {display_name}: {value}")
                found_project_info = True
        
        if not found_project_info:
            lines.append("  (no project information found)")
        
        lines.append("")
        
        # TECHNICAL DETAILS
        lines.append("⚙️  TECHNICAL DETAILS")
        lines.append("─" * 80)
        
        tech_fields = [
            ('Version Control', 'VERSION_CONTROL'),
            ('Version for Save', 'VERSION_FORSAVE'),
            ('Source Code Locked', 'Prj_C_SourceCodeLocked'),
        ]
        
        found_tech = False
        for display_name, key in tech_fields:
            value = data[key]
            if value is not None:
                if key == 'Prj_C_SourceCodeLocked':
                    locked_status = "Yes" if value.upper() == "TRUE" else "No"
                    lines.append(f"  {display_name}: {locked_status}")
                else:
                    lines.append(f"  {display_name}: {value}")
                found_tech = True
        
        # Programs list
        if data['Programs']:
            lines.append(f"  Programs/Subroutines: {', '.join(data['Programs'])}")
            found_tech = True
        
        if not found_tech and not data['Programs']:
            lines.append("  (no technical details found)")
        
        lines.append("")
        
        # COMMENTS
        if data['Comments']:
            lines.append("💬 PROJECT COMMENTS")
            lines.append("─" * 80)
            for comment in data['Comments']:
                if comment.strip():
                    lines.append(f"  {comment}")
            lines.append("")
        
        # Footer
        lines.append("═" * 80)
        if success:
            lines.append("Status: ✓ Successfully extracted all available passwords and information")
        else:
            lines.append("Status: ⚠ No passwords found - project may not be password protected")
        lines.append("═" * 80)
        
        return "\n".join(lines)
    
    def extract_and_scan(self):
        """Main extraction and scanning workflow."""
        if not self.isp_file_path:
            messagebox.showerror("Error", "Please select an ISP file first.")
            return
        
        # Disable button during processing
        self.extract_button.config(state=tk.DISABLED)
        self._display_result("Processing... Please wait.\n")
        self.root.update()
        
        try:
            # Step 1: Determine output file path
            self._append_result("Step 1: Determining output file path...\n")
            self.root.update()
            
            try:
                output_file = self.create_output_file(self.isp_file_path)
                self._append_result(f"Output file: {output_file}\n\n")
            except Exception as e:
                self._display_result(
                    f"ERROR: Failed to determine output file path:\n{str(e)}\n"
                )
                self.extract_button.config(state=tk.NORMAL)
                return
            
            # Step 2: Execute UnZip.exe
            self._append_result("Step 2: Executing UnZip.exe...\n")
            self.root.update()
            
            execution_success = self.execute_unzip(self.isp_file_path, output_file)
            
            if not execution_success:
                self._append_result("\nERROR: Failed to execute UnZip.exe\n")
                self.extract_button.config(state=tk.NORMAL)
                return
            
            self._append_result("Execution completed.\n\n")
            self.root.update()
            
            # Step 3: Verify extraction
            self._append_result("Step 3: Verifying extraction...\n")
            self.root.update()
            
            if not self.verify_extraction(output_file):
                unzip_exe_abs = UNZIP_EXE_PATH.resolve()
                cwd_abs = UNZIP_DIR.resolve()
                self._display_result(
                    f"ERROR: Extraction failed - output file is missing or empty.\n\n"
                    f"Input file: {self.isp_file_path}\n"
                    f"Output file: {output_file}\n"
                    f"UnZip.exe location: {unzip_exe_abs}\n"
                    f"Working directory: {cwd_abs}\n\n"
                    f"Possible issues:\n"
                    f"1. The ISP file may be invalid or corrupted\n"
                    f"2. UnZip.exe may have shown an error dialog (check for popup windows)\n"
                    f"3. Required DLLs (DELZIP179.DLL, ISPProjectUnZipper.dll) may be missing\n"
                    f"4. File permissions may be preventing extraction\n"
                    f"5. The output file path may be too long\n\n"
                    f"Check the console output for the return code and any error details."
                )
                self.extract_button.config(state=tk.NORMAL)
                return
            
            self._append_result("Extraction verified - output file found.\n\n")
            self.root.update()
            
            # Step 4: Parse extracted file
            self._append_result("Step 4: Parsing extracted file...\n")
            self.root.update()
            
            extracted_data = self.parse_extracted_files(output_file)
            
            # Step 5: Display results
            results_text = self.format_results(extracted_data, output_file)
            self._display_result(results_text)
            
            # Show success message in a popup if passwords were found
            has_project_pwd = extracted_data['Prj_PLCPwd'] is not None and extracted_data['Prj_PLCPwd']
            has_subroutine_pwds = len(extracted_data['P_Security']) > 0
            
            if has_project_pwd or has_subroutine_pwds:
                pwd_count = (1 if has_project_pwd else 0) + len(extracted_data['P_Security'])
                
                # Build success message
                success_msg = f"✓ Successfully extracted {pwd_count} password(s)!\n\n"
                if has_project_pwd:
                    success_msg += "• Project password found\n"
                if has_subroutine_pwds:
                    subroutine_count = len(extracted_data['P_Security'])
                    success_msg += f"• {subroutine_count} subroutine password(s) found\n"
                success_msg += "\nSee results panel for details."
                
                messagebox.showinfo("Extraction Successful!", success_msg)
            
        except Exception as e:
            self._display_result(
                f"ERROR: Unexpected error occurred:\n{str(e)}\n\n"
                f"Check console output for details."
            )
            self._log_to_console(f"Unexpected error: {e}")
        
        finally:
            # Re-enable button
            self.extract_button.config(state=tk.NORMAL)


def main():
    """Main entry point."""
    root = tk.Tk()
    app = ISPPasswordFinder(root)
    root.mainloop()


if __name__ == "__main__":
    main()

