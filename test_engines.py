"""Synthetic engineering fixtures except where bundled artifacts are named."""

import json
import runpy
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from itertools import pairwise
from pathlib import Path
from unittest.mock import patch

import context_hypotheses as ctx
from algorithms import accounting as acc, distributional as dist, ml_signtype as ml
from algorithms import network, reference_data as ref
from algorithms.common import analysis_scope, read_view, _load
from corpus_tools import CorpusTools
from database import Database, PROV_PASTED, PROV_USER_SEED, PROV_SYNTHETIC, PROV_CORPUS
from knossos_contracts import decode_quantity
from smart_query import DossierView
from tokenizer import project_units

ROOT = Path(__file__).resolve().parent
ALIGN = ROOT / "cross_corpus_2026-12-10" / "align.py"


class SyntheticEngines(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")
        self.addCleanup(self.db.con.close)

    def add(self, name, text, provenance=PROV_SYNTHETIC):
        self.db.add_tablet(name, text, provenance=provenance, mode="translit")

    def test_revision_g1_neighbors(self):
        for text in ("", "| ka |", "VIN ka |", "ka-ra | ku | [...] VIN ka", "ka-ra\nka"):
            units = self.db.tk.parse(text, "translit").units
            for left, right in pairwise(units):
                if left.line == right.line:
                    self.assertEqual(left.right, right.utype.value)

    def test_revision_g2_visible_only(self):
        def solve(text):
            return acc.solve_entries(acc.parse_account(text, "translit")).result.risultati

        for n in (2, 3):
            row = solve(f"ku-ro 2\nka-ra [...]\npo-to-ku-ro {n}")[-1]
            self.assertEqual(row["stato"], "incompleto")
            self.assertFalse(row["completo"])
            self.assertEqual(row["coincidenza_numerica"], n == 2)
            self.assertTrue(row["voci_non_valutate"])
        self.assertEqual(solve("ka-ra 2\nku-ro 2")[-1]["stato"], "esatto")
        self.assertNotIn("frazion", solve("ki-ro [...]\nku-ro 2")[-1]["motivo"])

    def test_revision_g2_linked(self):
        self.add("HT1A", "ku-ro 2\nka-ra [...]")
        self.add("HT1B", "ku-ro 1\npo-to-ku-ro 3")
        row = acc.link_tablet_faces(self.db, "HT1B", include_synthetic=True).risultati[0]["soluzione"][-1]
        self.assertEqual((row["delta"], row["stato"]), ("0", "incompleto"))
        self.assertEqual(row["voci_non_valutate"][0]["tablet_id"], "HT1A")

    def test_revision_g3_limit(self):
        import csv

        ct = CorpusTools(self.db)
        for n in (1, 500, 501):
            self.add("T", "ka-ka " * n)
            result = ct.kwic("ka", include_synthetic=True)
            self.assertEqual(result["totale"], n * 2)
            self.assertEqual(result["restituite"], min(1000, n * 2))
            self.assertEqual(result["troncato"], n > 500)
            rows = list(csv.DictReader(ct.export_csv(
                "kwic", query="ka", include_synthetic=True).splitlines()))
            self.assertEqual(len(rows), n * 2)
            self.assertEqual(rows[-1]["troncato"], "False")
            self.assertEqual(rows[-1]["totale"], str(2 * n))

    def test_revision_g4_boundaries(self):
        def pairs():
            return dist.extract_collocations(self.db, min_freq=1, include_synthetic=True).risultati

        self.assertEqual(pairs(), [])
        for sep in (" 2 ", " | ", " [...] ", "\n"):
            self.add("T", "ka-ra" + sep + "ku-ro")
            self.assertEqual(pairs(), [])
        self.add("T", "ka-ra ku-ro\n" + "ka-ra ka-ra\n" * 10 + "ku-ro ku-ro\n" * 10)
        negative = [r for r in pairs() if r["pmi"] < 0]
        self.assertTrue(negative)
        self.assertIn("inferiore", negative[0]["interpretazione_modello"])
        pair = dist.compute_sign_cooccurrences(self.db, min_freq=1, include_synthetic=True).risultati[0]
        self.assertIn("righe condivise", pair["interpretazione_modello"])

    def test_revision_g5_slots(self):
        for name in "ABC":
            self.add(name, "ka-ra-zzzz-ku-ro")
        self.add("D", "ka-ra-ku-te 1\nka-ra-ku-te 2")
        result = dist.alignment_evidence(self.db, include_synthetic=True).payload
        template = result.evidenza["espressioni_modello_elenco"][0]
        self.assertEqual(template["incomplete"], 3)
        self.assertEqual({s["tablet_id"] for s in template["fonti"]}, set("ABC"))
        self.assertEqual(template["fonti"][0]["positions"], ["AB077", "AB060", None, "AB081", "AB002"])
        sources = result.risultati[0]["fonti_candidato"]
        self.assertEqual([s["line"] for s in sources], [1, 2])
        self.assertNotEqual(sources[0]["contesto_vicino"], sources[1]["contesto_vicino"])

    def test_revision_g6_quantities(self):
        prefix = " ".join(u.glyphs for u in self.db.tk.parse("ka-ra VIN", "translit").units)
        self.db.add_tablet("A", prefix + " 𐝍", mode="glyph", site="HT", provenance=PROV_SYNTHETIC)

        def graph():
            return network.build_administrative_network(
                self.db, weight_mode="quantita", include_synthetic=True).risultati[0]["grafo"]

        def subject(g):
            return next(e for e in g["edges"] if e["source"] == "soggetto:ka-ra")

        edge = subject(graph())
        self.assertIsNone(edge["qty"])
        self.assertEqual(edge["quantity_status"], "unvalued")
        self.assertEqual((edge["weight"], edge["weight_basis"]), (1, "frequency"))
        self.db.add_tablet("B", "ka-ra VIN 2\nka-ra VIN 3", mode="translit",
                           site="HT", provenance=PROV_SYNTHETIC)
        g = graph()
        node = next(n for n in g["nodes"] if n["id"] == "soggetto:ka-ra")
        self.assertEqual((node["n_tavolette"], node["occurrences"]), (2, 3))
        edge = subject(g)
        self.assertEqual((edge["quantity_status"], edge["known_sum"], edge["qty"]), ("partial", "5", None))
        self.assertEqual({o["tablet_id"] for o in edge["observations"]}, {"A", "B"})
        row = network.site_commodity_network(self.db, include_synthetic=True).risultati[0]
        self.assertFalse(row["quantita_completa"])
        self.assertEqual(row["quantita_totale"], "5")
        self.assertEqual(len(row["osservazioni"]), 3)
        self.db.add_tablet("C", prefix + " 𐄇𐝍", mode="glyph", site="ZA", provenance=PROV_SYNTHETIC)
        unit = next(u for u in self.db.units("C") if u["utype"] == "quantita")
        q = ml.predict_sign_type(self.db, "C", unit["seq"], include_synthetic=True)
        self.assertEqual(q["quantity_evidence"]["status"], "partial")
        obs = network.aggregate_sites(read_view(self.db, analysis_scope(True))).observations
        self.assertEqual({o.source: (o.value, o.numeric_head) for o in obs if o.reason == "unvalued"},
                         {"A": (None, None), "C": (None, 1)})

    def test_revision_g7_comparator(self):
        rows = [{"tablet_id": str(i), "entity": "x", "contexts": ["header"] if i < 20 else [],
                 "label": "x", "glyph": "x"} for i in range(40)]
        for enabled in (True, False):
            for sample in ([], rows):
                chosen, tests, meta = ctx.test_contexts(ctx.OccurrenceTable({"word": sample}), bootstrap=enabled)
                self.assertEqual((chosen, tests), ([], []))
                self.assertEqual(bool(meta["senza_comparatore"]), bool(sample))
                self.assertEqual(meta["bootstrap"], enabled)
                self.assertEqual("disattivato" in meta["metodo"], not enabled)

    def test_revision_g8_identifiers(self):
        for word in (None, "", " ", "NOT_A_SIGN", "ka-ra", "AB077-AB060", "AB077 nonsense"):
            with self.assertRaises(ValueError):
                ml.predict_sign_type_free(self.db, word=word)
        for raw, status in ((None, "missing"), ("0", "zero"), ("0(+1 frazioni non valorizzate)", "unvalued"),
                            ("2(+1 frazioni non valorizzate)", "partial")):
            result = ml.predict_sign_type_free(self.db, word="AB077 AB060", next_utype="quantita", qty_next=raw)
            self.assertEqual(result["sign_id"], "AB077")
            evidence = result["qty_next_evidence"]
            self.assertEqual(evidence["status"], status)
            self.assertEqual(evidence["value"], "0" if status == "zero" else None)

    def test_revision_g9_identity(self):
        align = runpy.run_path(str(ALIGN))
        for seq in ([], ["?"], ["?", "?"]):
            self.assertEqual(align["classify"](seq, seq)[0], "not_comparable")
        self.assertEqual(align["classify"](["a"], ["a"])[0], "identical")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.json"
            for keys in (("T1", "T1."), ("T1.", "T1")):
                path.write_text(json.dumps({k: {"transcription": "𐘀"} for k in keys}))
                with self.assertRaises(ValueError):
                    align["read_kaphtor"](path, set(), {})
        data = ref._load_alignment()
        data["sigla"]["known_signs_counts"] = {"identical": 0, "length_diff": 745, "absent_in_source": 967}
        data["sigla"]["known_signs_identical_pct_of_present"] = 0
        with self.assertRaises(ValueError):
            ref.validate_alignment(data)

    def test_g1_neighbors(self):
        ins = self.db.tk.parse("ka-ra | | ku-ro 2\nka-ra | 1", "translit")
        units = ins.units
        rows = list(project_units(ins))
        self.assertGreater(len(rows), 4)
        for i, row in enumerate(rows):
            before = [u.utype.value for u in units[:i] if u.utype.value != "divisore"]
            after = [
                u.utype.value for u in units[i + 1 :] if u.utype.value != "divisore"
            ]
            self.assertEqual(row.previous_content, (["inizio"] + before)[-1])
            self.assertEqual(row.next_content, (after + ["fine"])[0])
            self.assertEqual(
                row.in_header, "quantita" not in before + [row.unit.utype.value]
            )

    def test_g2_ledger(self):
        text = "ka-ra 2 ki-ro 1 ku-ro 3 po-to-ku-ro 5"
        parsed = acc.parse_account(text, "translit", tablet_id="T1")
        run = acc.solve_entries(parsed, {"T2": 2})
        self.assertEqual([r["delta"] for r in run.result.risultati], ["0", "0"])
        first, second = run.contributions.values()
        self.assertEqual([o.reason for o in first], ["declared", "addend", "deficit"])
        self.assertEqual((second[-1].source, second[-1].value), ("T2", Fraction(2)))
        self.assertEqual(
            acc.solve_entries(parsed).result.to_dict(),
            acc.solve_tablet_gaps(text=text, tablet_id="T1", mode="translit").to_dict(),
        )
        self.assertIsNone(decode_quantity("-")[0])
        self.assertEqual(decode_quantity("1/2 (+1)"), (Fraction(1, 2), True))

    def test_g3_search_scope_and_query_bound(self):
        for name, origin in (
            ("B", PROV_USER_SEED),
            ("A", PROV_PASTED),
            ("C", PROV_SYNTHETIC),
        ):
            self.add(name, "ka-ka ka-ka", origin)
        tools = CorpusTools(self.db)
        with patch.object(self.db, "tokens", wraps=self.db.tokens) as reads:
            hits = tools.kwic("ka", limit=5)["occorrenze"]
            self.assertEqual([r["tablet_id"] for r in hits], list("AAAAB"))
            self.assertEqual(reads.call_count, 2)
        self.assertEqual(tools.kwic("ka", include_synthetic=True)["totale"], 12)
        self.assertEqual(len(tools.export_csv("kwic", query="ka").splitlines()), 9)
        self.assertEqual(sum(f["freq"] for f in tools._words(False).values()), 4)

    def test_g4_scopes_and_external_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "fixture.db")
            db = Database(path, bootstrap=False)
            try:
                db.add_tablet("A", "ku-ro 2", provenance=PROV_USER_SEED)
                old = read_view(db, analysis_scope())
                self.assertFalse(read_view(db, analysis_scope(site=True)).tablets)
                self.assertIs(old.rows, _load(db, False))
                with self.assertRaises(TypeError):
                    old.tablets["A"]["site"] = "X"
                writer = sqlite3.connect(path)
                try:
                    writer.execute("UPDATE tablets SET site='X'")
                    writer.commit()
                finally:
                    writer.close()
                self.assertEqual(_load(db, False)[0]["A"]["site"], "X")
                self.assertNotEqual(old.tablets["A"]["site"], "X")
            finally:
                db.con.close()

    def test_g4_old_generation_cannot_publish_disk_cache(self):
        from database import disk_cache_store

        with tempfile.TemporaryDirectory() as tmp:
            db = Database(str(Path(tmp) / "data.db"), bootstrap=False)
            try:
                epoch = db.snapshot_key()
                db.add_tablet("A", "ka-ra", provenance=PROV_SYNTHETIC)
                self.assertFalse(
                    disk_cache_store(db, "probe", "v1", {}, {}, epoch=epoch)
                )
            finally:
                db.con.close()

    def test_g5_manifest(self):
        for name in ("A", "B", "C"):
            self.add(name, "ka-ra-ku-ro")
        self.add("D", "ka-ra-ku-te")
        a = dist.alignment_evidence(self.db, include_synthetic=True)
        self.assertEqual(a, dist.alignment_evidence(self.db, include_synthetic=True))
        self.assertEqual(a.payload.risultati[0]["punteggio"], 6)
        self.add("D", "ka-ra-ku-ma")
        b = dist.alignment_evidence(self.db, include_synthetic=True)
        self.assertNotEqual(a.run.source_sha256, b.run.source_sha256)
        self.assertFalse(b.run.parameters["original_control_input_verified"])
        self.assertEqual(dist._smith_waterman("aa", "a")[3], (0, 1))

    def test_g6_directed_and_site(self):
        self.add("A", "ka-ra VIN 2")
        self.add("B", "ku-ro 1")
        view = read_view(self.db, analysis_scope(True))
        graph = network.project_graph(view, CorpusTools(self.db))
        self.assertTrue(graph.edges)
        self.assertTrue(all((b, a) not in graph.edges for a, b in graph.edges))
        summary = network.aggregate_sites(view)
        self.assertEqual(summary.logograms, 1)
        self.assertEqual(summary.observations[0].reason, "included")
        self.assertEqual(
            network.site_commodity_network(self.db, include_synthetic=True).risultati[
                0
            ]["quantita_totale"],
            "2",
        )

        def result(pure):
            return network.build_administrative_network(
                self.db, include_synthetic=True, force_pure=pure
            ).risultati

        self.assertEqual(result(True), result(False))

    def test_g7_universes_and_gate(self):
        self.add("A", "ka-ra ku-ro 2")
        self.assertFalse(any(ctx.OccurrenceTable.read(self.db).universes.values()))
        self.assertEqual(ctx.ContingencyCounts(4, 10, 20, 50).cells(), (4, 6, 16, 24))
        gate = ctx.ContextGate()
        self.assertFalse(gate.eligible("word", "ku-ro", "", "quantita", 20, 40))
        self.assertTrue(gate.eligible("word", "ka-ra", "", "header", 20, 40))
        self.assertEqual(ctx._bootstrap_ci([], "a", "b"), (None, None))

    def test_g7_no_valid_resamples(self):
        rows = [
            {
                "entity": label,
                "label": label,
                "glyph": "",
                "tablet_id": str(i),
                "site": "X",
                "contexts": ("header",) if label == "a" else (),
            }
            for i in range(50)
            for label in ("a", "b")
        ]
        with patch.object(ctx, "_bootstrap_ci", return_value=(None, None)):
            chosen, tests, _ = ctx.test_contexts(ctx.OccurrenceTable({"word": rows}))
        self.assertFalse(chosen)
        self.assertEqual(tests[0]["bootstrap95_diff"], [None, None])

    def test_g8_bundled_model(self):
        self.assertEqual(ml.model_provenance()["rows"], 6226)
        with self.assertRaises(ValueError):
            ml._verified_model(ml.SIGN_TYPE_MODEL_PATH.read_bytes() + b" ")
        for key, value in (
            ("temperature", float("nan")),
            ("alpha", 0),
            ("counts", {}),
            ("prior", {}),
            ("nclass", {}),
            ("feat_vals", {}),
        ):
            bad = ml.load_sign_type_model()
            bad[key] = value
            with self.assertRaises(ValueError):
                ml.validate_model(bad)
        a = ml._ml_stats(self.db, True)
        self.add("A", "ka-ra")
        self.assertIsNot(a, ml._ml_stats(self.db, True))

    def test_g9_bundled_outcomes(self):
        data = ref._load_alignment()
        self.assertEqual(len(data["sigla_divergences"]), 400)
        data["sigla_divergences"].pop()
        with self.assertRaises(ValueError):
            ref.validate_alignment(data)

    def test_g9_synthetic_editions(self):
        align = runpy.run_path(str(ALIGN))
        self.assertEqual(
            align["classify"](["a", "b"], ["b", "a"])[0], "segmentation_only"
        )
        self.assertEqual(align["classify"](["a"], ["?"])[0], "not_comparable")
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            db = Database(str(base / "data.db"), bootstrap=False)
            try:
                # Simulate the adapter's required provenance ONLY in this disposable DB.
                db.add_tablet("HT1", "ka-ra", mode="translit", provenance=PROV_CORPUS)
                glyphs = "".join(t["glyph"] for t in db.tokens("HT1"))
            finally:
                db.con.close()
            kap, sig, young = (base / name for name in ("kap", "sig", "young"))
            kap.write_text(json.dumps({"HT 1": {"transcription": glyphs}}))
            sig.write_text(
                json.dumps(
                    {
                        "documents": {
                            k: {
                                "sigla_id": k,
                                "corpus_key": "HT1",
                                "positions": [{"read": False}],
                            }
                            for k in ("B", "A")
                        }
                    }
                )
            )
            young.write_text(
                "<DT><B>HT 2</B><TABLE><TR><TD>a.</TD><TD>KA-RA</TD></TR></TABLE>"
            )
            params = dict(
                database=base / "data.db",
                registry=ROOT / "signs_db.json",
                kaphtor=kap,
                sigla=sig,
                younger=young,
                generated="synthetic",
            )
            args = [item for k, v in params.items() for item in ("--" + k, str(v))]
            params["younger"] = (young,)
            config = align["AlignmentConfig"](**params)
            result = align["run_alignment"](config)
            self.assertEqual(result["sigla"]["merged_faces"], 1)
            self.assertEqual(len(result["sigla_source_ids"]["HT1"]), 2)
            self.assertIn("HT1", result["kaphtor_source_ids"])
            self.assertEqual(result["kaphtor"]["counts"], {"identical": 1})
            self.assertEqual(result["younger"]["counts"], {"absent_in_source": 1})
            out = base / "out.json"
            subprocess.run(
                [sys.executable, str(ALIGN), *args, "--output", str(out)],
                check=True,
                capture_output=True,
            )
            self.assertEqual(ref._load_alignment(out), result)
            entries = ref.cross_source_comparison(
                tablet_id="HT1", alignment_path=out
            ).risultati
            self.assertEqual(entries[2]["esito"], "non_riportato_nel_file")
            sig.unlink()
            with self.assertRaises(FileNotFoundError):
                align["run_alignment"](config)

    def test_imports_no_sqlite_or_network(self):
        subprocess.run(
            [
                sys.executable,
                "-c",
                """
import runpy, sys
def guard(event, args):
    if event in ("sqlite3.connect", "socket.connect"):
        raise AssertionError(event)
sys.addaudithook(guard)
import main, context_hypotheses
runpy.run_path(sys.argv[1])
""",
                str(ALIGN),
            ],
            cwd=ROOT,
            check=True,
        )

    def test_dossier(self):
        self.add("HT1A", "ku-ro 2")
        self.add("HT1B", "ku-ro 3 po-to-ku-ro 5")
        view = DossierView.read(self.db, self.db.get_tablet("HT1B"))
        self.assertEqual(view.local_account.payload.risultati[-1]["delta"], "2")
        self.assertEqual(
            view.linked.payload["conto_con_facce"]["risultati"][0]["soluzione"][-1][
                "delta"
            ],
            "0",
        )
        self.assertEqual(
            view.local_account.run.parameters["provenance"], PROV_SYNTHETIC
        )


class TargetedCorrections(unittest.TestCase):
    """Isolated synthetic cases; corpus cases require the pinned snapshot."""

    def corpus(self):
        import hashlib
        import os

        from scraper import import_records, parse_lineara_js

        path = os.getenv("KNOSSOS_SNAPSHOT")
        if not path:
            self.skipTest("requires KNOSSOS_SNAPSHOT")
        raw = Path(path).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "9a14cc300201ac8ed07563c09b92142ab59de91a74e646b2e743ca6aeb695f5e")
        db = Database(":memory:")
        self.addCleanup(db.con.close)
        self.assertEqual(import_records(db, parse_lineara_js(raw.decode())[0])["importate"], 1712)
        return db

    def test_revision_corpus(self):
        db = self.corpus()
        view = read_view(db, analysis_scope())
        for units in view.units.values():
            for i, unit in enumerate(units):
                next_unit = units[i + 1] if i + 1 < len(units) else None
                expected = (next_unit["utype"] if next_unit and next_unit["line"] == unit["line"]
                            else "line_end")
                self.assertEqual(unit["right"], expected)
        metrics = dist.repeated_formulas(db).evidenza["metrica_esatta"]
        self.assertEqual(metrics["bigrammi_distinti"], 68)
        self.assertEqual(metrics["bigrammi_adiacenti_distinti"], 10)
        templates = dist.similar_expressions(db).evidenza["espressioni_modello_elenco"]
        self.assertEqual(sum(bool(t["incomplete"]) for t in templates), 5)
        for t in templates:
            self.assertEqual(t["incomplete"], sum(not w["complete"] for w in t["fonti"]))
            self.assertEqual(len(t["fonti"]), t["occorrenze"])
        for enabled in (True, False):
            chosen, tests, meta = ctx.brute_force_context_hypotheses(db, bootstrap=enabled)
            self.assertEqual((len(chosen), len(tests)), (74 if enabled else 75, 5684))
            self.assertEqual("disattivato" in meta["metodo"], not enabled)

    def test_g2_missing_vs_fraction(self):
        db = self.corpus()
        tablet = db.get_tablet("HT40")
        entry = next(e for e in acc.parse_account(tablet["raw_text"], tablet["mode"]).entries
                     if e["op"] == "ku-ro" and e["line"] == 4)
        self.assertEqual((entry["lost"], entry["value"], entry["unvalued"]), (True, None, []))
        lost = next(r for r in acc.solve_tablet_gaps(db, tablet_id="HT40").risultati if r["riga"] == 4)
        text = db.tk.parse("ku-ro", "translit").units[0].glyphs + " 𐝍"
        fraction = acc.solve_tablet_gaps(text=text, mode="glyph").risultati[0]
        for row in (lost, fraction):
            self.assertEqual(row["stato"], "non_risolvibile")
            self.assertIsNone(row["totale_dichiarato_T"])
        self.assertIn("frazioni non valorizzate: W", fraction["motivo"])
        self.assertIn("lacuna", lost["motivo"])
        self.assertNotIn("frazioni", lost["motivo"])

    def test_g3_replace_during_search(self):
        for replacement in ("ku", "ku-ku ku-ku"):
            with self.subTest(replacement=replacement):
                db = Database(":memory:")
                self.addCleanup(db.con.close)
                db.add_tablet("A", "ka-ka ka-ka", mode="translit")
                db.add_tablet("B", "ka-ra", mode="translit")
                tools = CorpusTools(db)
                original = db.tokens

                def replace(tid, db=db, replacement=replacement, original=original):
                    if tid == "A":
                        db.add_tablet("A", replacement, mode="translit")
                    return original(tid)

                with patch.object(db, "tokens", side_effect=replace):
                    result = tools.kwic("ka", limit=3)
                self.assertEqual(result, tools.kwic("ka", limit=3))
                self.assertEqual(result["totale"], 1)

    def test_g4_savepoint(self):
        for finish in ("commit", "rollback"):
            with self.subTest(finish=finish), tempfile.TemporaryDirectory() as tmp:
                db = Database(str(Path(tmp) / "synthetic.db"), bootstrap=False)
                try:
                    db.add_tablet("T", "ka-ra", mode="translit", site="HT", provenance=PROV_SYNTHETIC)

                    def check_site(expected, db=db):
                        self.assertEqual(db.get_tablet("T")["site"], expected)
                        self.assertEqual(read_view(db, analysis_scope(True)).tablets["T"]["site"], expected)
                        self.assertEqual(ml._ml_stats(db, True)["tabs"]["T"]["site"], expected)
                        dist.similar_expressions(db, include_synthetic=True)
                        ctx.brute_force_context_hypotheses(db)
                        if db.con.in_transaction:
                            for name in ("_load", "_ml_stats", "_similar_expressions", "context_hypotheses"):
                                self.assertFalse(db._get_cache(name))

                    check_site("HT")
                    db.con.execute("BEGIN")
                    db.con.execute("SAVEPOINT probe")
                    db.con.execute("UPDATE tablets SET site='ZA'")
                    view = read_view(db, analysis_scope(True))
                    self.assertEqual(view.tablets["T"]["site"], "ZA")
                    check_site("ZA")
                    db.con.execute("ROLLBACK TO probe")
                    check_site("HT")
                    self.assertTrue(db.con.in_transaction)
                    db.con.execute("RELEASE probe")
                    db.con.execute(finish)
                    check_site("HT")
                    self.assertIs(_load(db, True), _load(db, True))
                finally:
                    db.con.close()

    def test_g5_same_size_replacement(self):
        db = self.corpus()
        before = dist.alignment_evidence(db)
        tid = "PKZA11"
        candidate = next(r for r in before.payload.risultati if r["tavoletta_candidato"] == tid)
        old = next(u["glyphs"] for u in db.units(tid) if u["translit"] == candidate["candidato"])
        new = db.tk.parse("ka-ra", "translit").units[0].glyphs
        raw = db.get_tablet(tid)["raw_text"].replace(old, new, 1)
        db.add_tablet(tid, raw, mode="glyph", provenance=PROV_USER_SEED, source="synthetic QA only")
        after = dist.alignment_evidence(db)
        self.assertNotEqual(before.run.source_sha256, after.run.source_sha256)
        self.assertEqual([len(x.payload.risultati) for x in (before, after)], [13, 12])
        for evidence in (after, before):
            metric = evidence.payload.evidenza["metrica_esatta"]
            self.assertEqual((metric["parole_esaminate"], metric["espressioni_modello"]), (1326, 7))
            control = evidence.payload.evidenza["controllo_casuale"]
            self.assertEqual(control["soglie_provate"]["0.75"]["candidati_veri"], 13)
            self.assertFalse(control["applicabile_a_questa_soglia"])
            self.assertEqual(control["applicabilita"], "non_verificata")
            self.assertFalse(control["esperimento_ricostruibile"])

    def test_g7_nested_results(self):
        db = self.corpus()
        response = ctx.query_context_hypotheses(db)
        response["meta"]["confronti_eleggibili"] = -1
        response["ipotesi"][0]["bootstrap95_diff"].clear()
        response["ipotesi"][0]["stabilita"].clear()
        chosen, tests, meta = ctx.brute_force_context_hypotheses(db)
        tests[0]["wilson95"].clear()
        chosen.clear()
        meta["occorrenze"].clear()
        fresh, rows, info = ctx.brute_force_context_hypotheses(db)
        self.assertEqual(info["confronti_eleggibili"], 5684)
        self.assertTrue(info["occorrenze"])
        self.assertEqual(len(fresh), 74)
        self.assertEqual(len(rows[0]["wilson95"]), 2)
        again = ctx.query_context_hypotheses(db)["ipotesi"][0]
        self.assertEqual(len(again["bootstrap95_diff"]), 2)
        self.assertTrue(again["stabilita"])

    def test_g9_custom_metadata(self):
        from copy import deepcopy

        valid = ref._load_alignment()
        valid.update(schema=1, normalizer="2026-12-10", divergence_cap=400, generated="custom")
        valid["sigla"]["only_in_source_n"] = 45
        valid["sigla"]["only_in_source"] = [f"TEST{i}" for i in range(40)]
        valid["sigla"]["n_source_records"] = 790
        valid["sigla"]["n_documents"] = 833
        ref.validate_alignment(valid)
        for field, value in (
            ("merged_faces", -1), ("n_documents", 832),
            ("n_source_records", -1), ("n_source_records", 1712), ("n_compared", 1712.0),
            ("known_signs_counts", {"identical": 999999}),
            ("known_signs_counts", {"identical": 745, "absent_in_source": 966, "length_diff": 1}),
            ("known_signs_identical_pct_of_present", 99),
            ("identical_pct_of_compared", -1), ("only_in_source_n", 44),
            ("only_in_source", ["TEST"] * 40), ("only_in_source", ["TEST"]),
        ):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                bad = deepcopy(valid)
                bad["sigla"][field] = value
                ref.validate_alignment(bad)

    def test_g3_second_connection(self):
        for journal in ("delete", "wal"):
            for change in ("short", "equal", "repeated"):
                with self.subTest(journal=journal, change=change), tempfile.TemporaryDirectory() as tmp:
                    self._external_commit(str(Path(tmp) / "synthetic.db"), journal, change)

    def _external_commit(self, path, journal, change):
        from concurrent.futures import ThreadPoolExecutor
        from contextlib import closing

        db = Database(path, bootstrap=False)
        with closing(db.con), ThreadPoolExecutor(max_workers=1) as pool:
            self.assertEqual(db.con.execute(f"PRAGMA journal_mode={journal}").fetchone()[0], journal)
            db.add_tablet("A", "ka-ka ka-ka", mode="translit")
            db.add_tablet("B", "ka-ra\nka-ka", mode="translit")
            db.add_tablet("AA", "ka-ka", mode="translit", provenance=PROV_SYNTHETIC)
            tools = CorpusTools(db)
            select = tools._matching_tokens
            attempts = []

            def commit(text):
                writer = Database(path, bootstrap=False)
                with closing(writer.con):
                    self.assertIsNot(writer.con, db.con)
                    writer.add_tablet("A", text, mode="translit")
                    self.assertFalse(writer.con.in_transaction)
                    return len(writer.tokens("A"))

            def interrupt(*args):
                rows = select(*args)
                attempts.append([r["tablet_id"] for r in rows])
                if len(attempts) == 1 or change == "repeated":
                    self.assertFalse(db.con.in_transaction)
                    before = db.snapshot_key()
                    text = "ku" if change == "short" else (
                        "ka-ra ku-ku" if len(attempts) % 2 else "ku-ku ka-ra")
                    size = pool.submit(commit, text).result(timeout=10)
                    self.assertEqual(size, 1 if change == "short" else 4)
                    after = db.snapshot_key()
                    self.assertEqual(before[:3], after[:3])
                    self.assertNotEqual(before[3], after[3])
                return rows

            with patch.object(tools, "_matching_tokens", side_effect=interrupt):
                if change == "repeated":
                    with self.assertRaisesRegex(RuntimeError, "changed repeatedly"):
                        tools.kwic("ka", limit=3, width=1)
                    self.assertEqual(len(attempts), 3)
                    return
                result = tools.kwic("ka", limit=3, width=1)
            expected = ["B"] * 3 if change == "short" else ["A", "B", "B"]
            self.assertEqual(attempts, [["A"] * 3, expected])
            self.assertEqual(result, tools.kwic("ka", limit=3, width=1))
            hits = result["occorrenze"]
            self.assertEqual([r["tablet_id"] for r in hits], expected)
            self.assertEqual(hits[0]["sinistra"], [])
            self.assertEqual(hits[0]["destra"][0]["lettura"], "ra")
            self.assertEqual(hits[expected.index("B") + 1]["sinistra"][0]["lettura"], "/")


    @patch.dict("os.environ", KNOSSOS_NO_DISK_CACHE="0")
    def test_g4_transaction_outcomes(self):
        from contextlib import closing

        source = self.corpus()
        for finish in ("savepoint", "commit", "rollback"):
            with self.subTest(finish=finish), tempfile.TemporaryDirectory() as tmp:
                path = str(Path(tmp) / "copy.db")
                db = Database(path, bootstrap=False)
                with closing(db.con), closing(sqlite3.connect(path)) as observer:
                    source.con.backup(db.con)
                    self._check_caches(db, True)
                    db.con.execute("BEGIN")
                    db.con.execute("SAVEPOINT probe")
                    db.con.execute("UPDATE tablets SET provenance=? WHERE id='PKZA11'", (PROV_SYNTHETIC,))
                    self._check_caches(db, False)
                    sql = "SELECT provenance FROM tablets WHERE id='PKZA11'"
                    self.assertEqual(observer.execute(sql).fetchone()[0], PROV_CORPUS)
                    changes = db.con.total_changes
                    if finish == "savepoint":
                        db.con.execute("ROLLBACK TO probe")
                        self.assertTrue(db.con.in_transaction)
                        self.assertEqual(changes, db.con.total_changes)
                        self._check_caches(db, True)
                    db.con.execute("RELEASE probe")
                    db.con.execute("ROLLBACK" if finish == "rollback" else "COMMIT")
                    self.assertFalse(db.con.in_transaction)
                    retained = finish == "commit"
                    self.assertEqual(observer.execute(sql).fetchone()[0],
                                     PROV_SYNTHETIC if retained else PROV_CORPUS)
                    self._check_caches(db, not retained)
                    self.assertIs(_load(db, False), _load(db, False))
                    db._cache.clear()
                    # The persisted results must work even without recomputation.
                    with patch.object(dist, "_similar_expressions_uncached", side_effect=AssertionError), \
                            patch.object(ctx, "test_contexts", side_effect=AssertionError):
                        self._check_caches(db, not retained)

    def _check_caches(self, db, present):
        tid = "PKZA11"
        self.assertEqual(db.get_tablet(tid)["provenance"] == PROV_CORPUS, present)
        self.assertEqual(tid in read_view(db, analysis_scope()).tablets, present)
        self.assertEqual(tid in ml._ml_stats(db, False)["tabs"], present)
        matches = dist.similar_expressions(db, top=500).risultati
        self.assertEqual(any(r["tavoletta_candidato"] == tid for r in matches), present)
        words = db.con.execute(
            "SELECT count(*) FROM units u JOIN tablets t ON u.tablet_id=t.id "
            "WHERE t.provenance=? AND u.utype='parola' AND u.complete AND u.translit<>''",
            (PROV_CORPUS,)).fetchone()[0]
        meta = ctx.brute_force_context_hypotheses(db, bootstrap=False)[2]
        self.assertEqual(meta["occorrenze"]["word"], words)
        if db.con.in_transaction:
            for name in ("_load", "_ml_stats", "_similar_expressions", "context_hypotheses"):
                self.assertFalse(db._get_cache(name))


    def test_g9_reference_identifiers(self):
        valid = ref._load_alignment()
        valid.update(schema=1, normalizer="2026-12-10", divergence_cap=400, generated="custom")
        valid["sigla"]["n_documents"] += 1  # Keyless documents do not create records.
        rows = valid["sigla_divergences"]
        only = valid["sigla"]["only_in_source"]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "custom.json"
            path.write_text(json.dumps(valid), encoding="utf-8")
            self.assertEqual(ref._load_alignment(path), valid)
            for container, field, wrong in (
                (rows[0], "id", rows[1]["id"]),
                (rows[0], "id", rows[1]["id"].lower()),
                (rows[0], "id", " . "),
                (rows[0], "id", "HT\x001"),
                (rows[0], "id", None),
                (only, 0, only[1].lower()),
                (only, 0, " . "),
                (only, 0, rows[0]["id"].replace(".", "")),
                (valid, "divergence_cap", 399),
                (valid, "divergence_cap", 400.0),
                (valid, "sigla_divergences", rows + [dict(rows[0], id="EXTRA")]),
                (valid, "schema", True),
                (valid["sigla"], "identical_pct_of_present", 37.3),
                (valid["sigla"], "n_source_records", 14),
            ):
                with self.subTest(field=field, wrong=wrong):
                    original = container[field]
                    container[field] = wrong
                    path.write_text(json.dumps(valid), encoding="utf-8")
                    container[field] = original
                    with self.assertRaises(ValueError):
                        ref._load_alignment(path)

    def test_g9_source_join_is_not_local_identity(self):
        # Synthetic: the database keeps periods, the edition join drops them.
        align = runpy.run_path(str(ALIGN))
        local = {"T1": ["a"], "T1.": ["b"]}
        rows, known, only = align["run_comparison"](
            list(local), {key: [] for key in local}, local, {"T1": ["c"]}, {"T1": []})
        results = {source: {
            "rows": rows, "known_rows": known, "only_in_source": only, "n_source": 1}
            for source in ref.CROSS_SOURCE_SOURCES}
        data = align["summarize"](results, len(local), "custom")
        self.assertEqual(len(data["sigla_divergences"]), 2)
        ref.validate_alignment(data)
        data["sigla"]["n_source_records"] = 2
        with self.assertRaises(ValueError):
            ref.validate_alignment(data)
