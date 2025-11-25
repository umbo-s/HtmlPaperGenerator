import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from tkinter import filedialog, messagebox
import pandas as pd
import os
import re
from datetime import datetime
from logic.models import PaperRecord, build_html_from_record

OUTPUT_TXT = "output.txt"
OUTPUT_HTML = "publications_generated.html"


class PaperHTMLGeneratorUI(ttk.Window):
    def __init__(self):
        super().__init__(themename="superhero")  # cambia qui per "darkly", "cyborg", ecc.
        self.title("Paper HTML Generator ")
        self.geometry("1000x1000")
        self.minsize(900, 600)

        # Dataframe and row pointer
        self.df = None
        self.current_row = 0
        self.filename = None

        # UI state
        self.auto_increment = ttk.BooleanVar(value=True)

        self._build_menu()
        self._build_main()
        self._bind_shortcuts()

    def _build_menu(self):
        menubar = ttk.Menu(self)
        filem = ttk.Menu(menubar, tearoff=0,bg='lightgray')
        filem.add_command(label='Open Excel/CSV...', command=self.load_excel)
        filem.add_command(label='Save preview to output.txt', command=self.save_preview_to_output)
        filem.add_command(label='Export all rows to HTML', command=self.export_all_to_html)
        filem.add_separator()
        filem.add_command(label='Quit', command=self.quit)
        menubar.add_cascade(label='File', menu=filem)
        self.config(menu=menubar)

    def _build_main(self):
        # top: preview
        top = ttk.Frame(self, padding=20, bootstyle="secondary")
        top.pack(side=TOP, fill=BOTH, expand=True)

        lbl = ttk.Label(top, text='Live HTML Preview', font=("Segoe UI", 14, "bold"))
        lbl.pack(anchor=W)
        self.preview = ttk.Text(top, height=16, wrap="word", font=("Consolas", 12))
        self.preview.pack(fill=BOTH, expand=True, pady=(5, 10))
        # preview read-only by default
        self.preview.configure(state="disabled")#normal per editabile solo alla creazione

        # bottom: form and controls
        bottom = ttk.Frame(self, padding=10)
        bottom.pack(side=BOTTOM, fill=X)

        form = ttk.Frame(bottom)
        form.pack(fill=X, pady=(5, 10))

        # small helper for entries
        def add_entry(row, label_text, widget_type='entry', height=2):
            ttk.Label(form, text=label_text, font=("Helvetica", 12, "bold")).grid(column=0, row=row, sticky=W, pady=3)
            if widget_type == 'entry':
                e = ttk.Entry(form, bootstyle="info")
                e.grid(column=1, row=row, sticky=EW, padx=6)
                form.grid_columnconfigure(1, weight=1)
                return e
            else:
                t = ttk.Text(form, height=height, font=("Helvetica", 12, "bold"))
                t.grid(column=1, row=row, sticky=EW, padx=6)
                form.grid_columnconfigure(1, weight=1)
                return t

        # === Fields ===
        self.e_index = add_entry(0, 'Index (e.g. [C332]):')
        self.e_authors = add_entry(1, 'Authors:')
        self.t_title = add_entry(2, 'Title:', widget_type='text', height=3)
        self.e_venue = add_entry(3, 'Venue (full name):')
        self.e_abbrev = add_entry(4, 'Venue (abbrev: eg ACM CCS):')
        self.e_location = add_entry(5, 'Location (city, country):')
        self.e_date = add_entry(6, 'Date (e.g. June 23–26, 2025):')
        self.e_doi = add_entry(7, 'DOI:')
        
        ttk.Label(form, text="Selected Publication:", font=("Helvetica", 12, "bold")).grid(column=0, row=8, sticky=W, pady=3)
        self.selected_publication = ttk.BooleanVar(value=False)
        ttk.Checkbutton(form, text="Mark as selected publication", variable=self.selected_publication,
                       bootstyle="round-toggle").grid(column=1, row=8, sticky=W, padx=6)
        
        
        
        

        # === RANKINGS ===
        ttk.Label(form, text="Rankings:", font=("Helvetica", 12, "bold")).grid(column=0, row=9, sticky=W, pady=3)
        ranking_frame = ttk.Labelframe(form, text="Ranking values", bootstyle="secondary")
        ranking_frame.grid(column=1, row=9, sticky=EW, padx=6, pady=3)

        self.rank_fields = {}

        def add_rank_field(label, row):
            ttk.Label(ranking_frame, text=label, width=14).grid(column=0, row=row, sticky=W, pady=2)
            e = ttk.Entry(ranking_frame, width=15, bootstyle="info")
            e.grid(column=1, row=row, sticky=W, padx=4)
            self.rank_fields[label] = e

        add_rank_field("GGS", 0)
        add_rank_field("CORE", 1)
        add_rank_field("LiveSHINE", 2)
        add_rank_field("Acceptance Rate", 3)

        ttk.Separator(ranking_frame, orient="horizontal").grid(column=0, row=4, columnspan=2, sticky=EW, pady=4)
        
        # Container per campi extra dinamici
        self.extra_fields_frame = ttk.Frame(ranking_frame)
        self.extra_fields_frame.grid(column=0, row=5, columnspan=2, sticky=EW, pady=2)
        
        # Lista per tenere traccia dei campi extra
        self.extra_rank_fields = []
        
        # Bottone per aggiungere campi extra
        self.add_extra_btn = ttk.Button(
            ranking_frame, 
            text="+ Add Extra Ranking", 
            bootstyle="success-outline",
            command=self.add_extra_ranking_field
        )
        self.add_extra_btn.grid(column=0, row=6, columnspan=2, pady=4)

        # Create a unified ranking StringVar BEFORE any binding
        self.e_ranking = ttk.StringVar()

    

        # Bind updates to every ranking field
        for e in self.rank_fields.values():
            e.bind("<KeyRelease>", lambda evt: self._update_combined_ranking_and_preview())

        # Controls
        ctrl = ttk.Frame(bottom)
        ctrl.pack(fill=X, pady=(10, 0))

        style = ttk.Style()
        style.configure("TButton", font=("Helvetica", 12, "bold"), padding=6)

        # corrected: use string bootstyle and no non-existing Rounded.TButton style
        self.btn_save_next = ttk.Button(
            ctrl,
            text='Save & Next',
            bootstyle="success",
            command=self.save_and_next
        )
        self.btn_save_next.pack(side=LEFT)

        # removed style="Rounded.TButton" and changed bootstyle to strings
        ttk.Button(ctrl, text='Previous', bootstyle="info", command=self.previous_row).pack(side=LEFT, padx=(6, 0))
        ttk.Button(ctrl, text='Next (no save)', bootstyle="info", command=self.next_row).pack(side=LEFT, padx=(6, 0))

        ttk.Checkbutton(ctrl, text='Auto-increment index on save', variable=self.auto_increment,
                        bootstyle="round-toggle").pack(side=LEFT, padx=(12, 0))

        self.status = ttk.Label(ctrl, text='No file loaded.', bootstyle="secondary")
        self.status.pack(side=RIGHT)

        # Live preview bindings
        for w in [self.e_index, self.e_authors, self.e_venue, self.e_abbrev,
                self.e_location, self.e_date, self.e_doi]:
            w.bind('<KeyRelease>', lambda e: self._update_preview())
        self.t_title.bind('<KeyRelease>', lambda e: self._update_preview())



    def _bind_shortcuts(self):
        self.bind('<Control-s>', lambda e: self.save_preview_to_output())
    def add_extra_ranking_field(self):
        """Aggiunge una nuova coppia di campi Extra Name/Value"""
        row_num = len(self.extra_rank_fields)
        
        # Frame per questa coppia di campi
        field_frame = ttk.Frame(self.extra_fields_frame)
        field_frame.grid(column=0, row=row_num, columnspan=2, sticky=EW, pady=1)
        field_frame.grid_columnconfigure(1, weight=1)
        field_frame.grid_columnconfigure(3, weight=1)
        
        # Label e Entry per il nome
        ttk.Label(field_frame, text="Extra Name:", width=12).grid(column=0, row=0, sticky=W, padx=(0,2))
        name_entry = ttk.Entry(field_frame, width=12, bootstyle="info")
        name_entry.grid(column=1, row=0, sticky=EW, padx=(0,8))
        
        # Label e Entry per il valore
        ttk.Label(field_frame, text="Value:", width=6).grid(column=2, row=0, sticky=W, padx=(0,2))
        value_entry = ttk.Entry(field_frame, width=12, bootstyle="info")
        value_entry.grid(column=3, row=0, sticky=EW, padx=(0,4))
        
        # Bottone per rimuovere questa coppia
        remove_btn = ttk.Button(
            field_frame, 
            text="x", 
            bootstyle="danger-outline",
            width=3,
            command=lambda: self.remove_extra_ranking_field(field_frame, name_entry, value_entry, remove_btn)
        )
        remove_btn.grid(column=4, row=0, padx=2)
        
        # Salva i riferimenti
        field_data = {
            'frame': field_frame,
            'name_entry': name_entry,
            'value_entry': value_entry,
            'remove_btn': remove_btn
        }
        self.extra_rank_fields.append(field_data)
        
        # Bind per aggiornamento anteprima
        name_entry.bind("<KeyRelease>", lambda e: self._update_combined_ranking_and_preview())
        value_entry.bind("<KeyRelease>", lambda e: self._update_combined_ranking_and_preview())
        
        # Focus sul nuovo campo nome
        name_entry.focus_set()

    def remove_extra_ranking_field(self, frame, name_entry, value_entry, remove_btn):
        """Rimuove una coppia di campi Extra Name/Value"""
        # Trova e rimuove dalla lista
        for i, field_data in enumerate(self.extra_rank_fields):
            if field_data['frame'] == frame:
                self.extra_rank_fields.pop(i)
                break
        
        # Distruggi il frame (e tutti i suoi figli)
        frame.destroy()
        
        # Riorganizza i frame rimanenti
        for i, field_data in enumerate(self.extra_rank_fields):
            field_data['frame'].grid(row=i)
            
        # Aggiorna l'anteprima
        self._update_combined_ranking_and_preview()

    def _update_combined_ranking_and_preview(self):
        """Helper per aggiornare ranking e anteprima"""
        # # Aggiorna il ranking combinato
        # parts = []
        # for label, entry in self.rank_fields.items():
        #     val = entry.get().strip()
        #     if val:
        #         parts.append(f"{label}: {val}")
        
        # # Aggiungi i campi extra dinamici
        # for field_data in self.extra_rank_fields:
        #     extra_name = field_data['name_entry'].get().strip()
        #     extra_value = field_data['value_entry'].get().strip()
        #     if extra_name and extra_value:
        #         parts.append(f"{extra_name}: {extra_value}")
        
        # self.e_ranking.set("; ".join(parts))
        self._update_preview()

    # ----------------- File loading / navigation -----------------
    def load_excel(self):
        f = filedialog.askopenfilename(filetypes=[('Excel files', '*.xlsx'), ('Excel files (old)', '*.xls'), ('CSV files', '*.csv'), ('All files', '*.*')])
        if not f:
            return
        try:
            if f.lower().endswith('.csv'):
                df = pd.read_csv(f, dtype=str).fillna('')
            else:
                df = pd.read_excel(f, dtype=str, engine='openpyxl').fillna('')
        except Exception as ex:
            messagebox.showerror('Error', f'Failed to open file:\n{ex}')
            return
        df.columns = [c.strip().lower() for c in df.columns]
        self.df = df
        self.filename = f
        self.current_row = 0
        self.status.config(text=f'{os.path.basename(f)} — Row 1 / {len(self.df)}')
        self._load_row_into_form()

    def _row_to_record(self, row_ser) -> PaperRecord:
        mapping = {
            'index': ['index', 'id', 'ref'],
            'authors': ['authors', 'author'],
            'title': ['title'],
            'venue': ['venue', 'conference', 'proceedings'],
            'abbrev': ['abbrev', 'venue_abbrev', 'short'],
            'location': ['location', 'city', 'place'],
            'date': ['date', 'when'],
            'doi': ['doi'],
            'ranking': ['ranking', 'score']
        }
        d = {}
        for target, keys in mapping.items():
            for k in keys:
                if k in row_ser.index:
                    d[target] = str(row_ser.get(k, '') or '')
                    break
            else:
                d[target] = ''
        return PaperRecord(d)

    def _load_row_into_form(self):
        if self.df is None or not (0 <= self.current_row < len(self.df)):
            return

        row = self.df.iloc[self.current_row]
        rec = self._row_to_record(row)

        # --- Campi principali ---
        #self.e_index.delete(0, "end"); self.e_index.insert(0, rec.index)
        self.e_authors.delete(0, "end"); self.e_authors.insert(0, rec.authors)
        self.t_title.delete('1.0', "end"); self.t_title.insert('1.0', rec.title)
        self.e_venue.delete(0, "end"); self.e_venue.insert(0, rec.venue)
        self.e_abbrev.delete(0, "end"); self.e_abbrev.insert(0, rec.abbrev)
        self.e_location.delete(0, "end"); self.e_location.insert(0, rec.location)
        self.e_date.delete(0, "end"); self.e_date.insert(0, rec.date)
        self.e_doi.delete(0, "end"); self.e_doi.insert(0, rec.doi)
        #set selected publication
        self.selected_publication.set(False)

        # --- Ranking: pulizia campi ---
        for entry in self.rank_fields.values():
            entry.delete(0, "end")
        
        # Pulisci campi extra esistenti
        for field_data in self.extra_rank_fields[:]:  # copia la lista per evitare problemi durante rimozione
            self.remove_extra_ranking_field(
                field_data['frame'], 
                field_data['name_entry'], 
                field_data['value_entry'], 
                field_data['remove_btn']
            )

        # --- Riempimento ranking ---
        extra_rankings = []  # Lista per rankings non standard
        
        if isinstance(rec.ranking, dict):
            # Caso ideale: già un dizionario
            for k, v in rec.ranking.items():
                if k in self.rank_fields:
                    self.rank_fields[k].insert(0, v)
                else:
                    # Ranking non standard → aggiungi alla lista extra
                    extra_rankings.append((k, v))
        elif isinstance(rec.ranking, str) and rec.ranking.strip():
            # Compatibilità con vecchi file: "GGS: A; CORE: A; LiveSHINE: A+"
            parts = re.split(r';\s*', rec.ranking)
            for p in parts:
                if ':' in p:
                    k, v = map(str.strip, p.split(':', 1))
                    if k in self.rank_fields:
                        self.rank_fields[k].insert(0, v)
                    else:
                        extra_rankings.append((k, v))
        
        # Crea campi extra dinamici per i ranking non standard
        for name, value in extra_rankings:
            self.add_extra_ranking_field()
            # Riempi l'ultimo campo aggiunto
            if self.extra_rank_fields:
                last_field = self.extra_rank_fields[-1]
                last_field['name_entry'].insert(0, name)
                last_field['value_entry'].insert(0, value)

        # Reset del toggle "selected publication"
        self.selected_publication.set(False)

        if  self.auto_increment.get():
            self._increment_index_field()
        self._update_preview()


    def previous_row(self):
        if self.df is None: return
        if self.current_row > 0:
            self.current_row -= 1
            self.status.config(text=f'{os.path.basename(self.filename)} — Row {self.current_row + 1} / {len(self.df)}')
            self._load_row_into_form()

    def next_row(self):
        if self.df is None: return
        if self.current_row + 1 < len(self.df):
            self.current_row += 1
            self.status.config(text=f'{os.path.basename(self.filename)} — Row {self.current_row + 1} / {len(self.df)}')
            self._load_row_into_form()

    def _collect_form(self) -> PaperRecord:
        d = {
            'index': self.e_index.get().strip(),
            'authors': self.e_authors.get().strip(),
            'title': self.t_title.get('1.0', "end").strip(),
            'venue': self.e_venue.get().strip(),
            'abbrev': self.e_abbrev.get().strip(),
            'location': self.e_location.get().strip(),
            'date': self.e_date.get().strip(),
            'doi': self.e_doi.get().strip()
        }

        # === Ranking dictionary ===
        ranking_dict = {}
        for name, entry in self.rank_fields.items():
            val = entry.get().strip()
            if val:
                ranking_dict[name] = val

        # Aggiungi i campi extra dinamici
        for field_data in self.extra_rank_fields:
            extra_name = field_data['name_entry'].get().strip()
            extra_value = field_data['value_entry'].get().strip()
            if extra_name and extra_value:
                ranking_dict[extra_name] = extra_value

        d['ranking'] = ranking_dict

        return PaperRecord(d)


    def _update_preview(self):
        rec = self._collect_form()
        html = build_html_from_record(rec)
        # write into preview (temporarily enable)
        self.preview.configure(state="normal")
        self.preview.delete('1.0', "end")
        self.preview.insert("end", html)
        # make read-only again
        self.preview.configure(state="disabled")

    def save_and_next(self):
        # read preview content even if Text is disabled
        self.preview.configure(state="normal")
        html = self.preview.get('1.0', "end").strip()
        self.preview.configure(state="disabled")

        if not html:
            messagebox.showwarning('Warning', 'Preview is empty; nothing to save.')
            return
        

        # Leggi contenuto esistente se il file esiste
        existing_content = ""
        if os.path.exists(OUTPUT_TXT):
            with open(OUTPUT_TXT, 'r', encoding='utf-8') as fh:
                existing_content = fh.read()
        
        # Se è selezionato come pubblicazione selezionata, aggiungi alla sezione SELECTED
        if self.selected_publication.get():
            selected_marker = "SELECTED\n"
            if selected_marker in existing_content:
                # Inserisci dopo il marker SELECTED esistente
                parts = existing_content.split(selected_marker, 1)
                existing_content = parts[0] + selected_marker+ "\n\n" + html + parts[1]
            else:
                # Crea nuova sezione SELECTED
                existing_content = existing_content + "\n\n" + selected_marker + "\n"+ html
        
        
        # Scrivi nuovo HTML all'inizio + contenuto esistente
        with open(OUTPUT_TXT, 'w', encoding='utf-8') as fh:
            fh.write(html + '\n\n' + existing_content)
        
        if self.df is not None and self.current_row + 1 < len(self.df):
            self.current_row += 1
            self.status.config(text=f'{os.path.basename(self.filename)} — Row {self.current_row + 1} / {len(self.df)}')
            self._load_row_into_form()
            # Incrementa l'index DOPO aver caricato la nuova riga

        else:
            messagebox.showinfo('Saved', 'Entry saved to output.txt')

    def _increment_index_field(self):
        idx = self.e_index.get().strip()
        if not idx:
            return
        has_brackets = idx.startswith('[') and idx.endswith(']')
        core = idx[1:-1] if has_brackets else idx
        m = re.search(r'(\d+)(?!.*\d)', core)
        if m:
            num = str(int(m.group(1)) + 1)
            start, end = m.span(1)
            new_core = core[:start] + num + core[end:]
            new_idx = f'[{new_core}]' if has_brackets else new_core
            self.e_index.delete(0, "end")
            self.e_index.insert(0, new_idx)

    def save_preview_to_output(self):
        self.preview.configure(state="normal")
        html = self.preview.get('1.0', "end").strip()
        self.preview.configure(state="disabled")
        if not html:
            messagebox.showwarning('Empty', 'Nothing in preview to save')
            return
        
        existing_content = ""
        if os.path.exists(OUTPUT_TXT):
            with open(OUTPUT_TXT, 'r', encoding='utf-8') as fh:
                existing_content = fh.read()
        
        # Scrivi nuovo HTML all'inizio + contenuto esistente
        with open(OUTPUT_TXT, 'w', encoding='utf-8') as fh:
            fh.write(html + '\n' + existing_content)
        
        selected_msg = " (marked as SELECTED)" if self.selected_publication.get() else ""
        messagebox.showinfo('Saved', f'Preview prepended to {OUTPUT_TXT}{selected_msg}')

    def export_all_to_html(self):
        entries = []
        if self.df is not None:
            for i in range(len(self.df)):
                row = self.df.iloc[i]
                rec = self._row_to_record(row)
                entries.append(build_html_from_record(rec))
        else:
            self.preview.configure(state="normal")
            txt = self.preview.get('1.0', "end").strip()
            self.preview.configure(state="disabled")
            if txt:
                entries.append(txt)

        if not entries:
            messagebox.showwarning('Nothing', 'No entries to export')
            return

        header = f"<!-- Generated on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} -->\n<html><head><meta charset=\"utf-8\"></head><body>\n"
        footer = '\n</body></html>'
        body = '\n'.join(entries)
        with open(OUTPUT_HTML, 'w', encoding='utf-8') as fh:
            fh.write(header + body + footer)
        messagebox.showinfo('Exported', f'All entries exported to {OUTPUT_HTML}')
