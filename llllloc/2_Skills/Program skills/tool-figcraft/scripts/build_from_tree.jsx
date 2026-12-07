// Builds an editable AE comp from a normalized design tree (figma_02R3_normalized.json or figcraft_02R3_normalized.json).
// Text = live text layers, cards and blobs = shape layers, photos = footage cropped to fill by a mask.
// Usage inside run_jsx_json: set TREE_PATH, then $.evalFile(this file). Returns a summary via __write if present.
function buildFromTree(treePath, folder) {
    var f = new File(treePath); f.encoding = "UTF-8"; f.open("r"); var src = f.read(); f.close();
    var t = eval("(" + src + ")");
    function rgb(h) { h = h.replace("#", ""); return [parseInt(h.substr(0, 2), 16) / 255, parseInt(h.substr(2, 2), 16) / 255, parseInt(h.substr(4, 2), 16) / 255]; }
    app.beginUndoGroup("Build " + t.tool + " tree");
    var comp = app.project.items.addComp(t.tool + " " + t.frame + " rebuild", t.w, t.h, 1, 10, 25);
    if (folder) comp.parentFolder = folder;
    var bg = comp.layers.addSolid(rgb(t.bg), "bg", t.w, t.h, 1); bg.moveToEnd();
    var counts = { shape: 0, text: 0, image: 0, failed: [] };
    for (var i = 0; i < t.layers.length; i++) {
        var L = t.layers[i];
        try {
            if (L.kind == "rect" || L.kind == "ellipse") {
                var s = comp.layers.addShape(); s.name = L.name;
                var g = s.property("ADBE Root Vectors Group").addProperty("ADBE Vector Group");
                var shp = g.property("ADBE Vectors Group").addProperty(L.kind == "rect" ? "ADBE Vector Shape - Rect" : "ADBE Vector Shape - Ellipse");
                shp.property(L.kind == "rect" ? "ADBE Vector Rect Size" : "ADBE Vector Ellipse Size").setValue([L.w, L.h]);
                if (L.kind == "rect") shp.property("ADBE Vector Rect Roundness").setValue(L.r || 0);
                var fill = g.property("ADBE Vectors Group").addProperty("ADBE Vector Graphic - Fill");
                fill.property("ADBE Vector Fill Color").setValue(rgb(L.fill));
                fill.property("ADBE Vector Fill Opacity").setValue(L.opacity == null ? 100 : L.opacity);
                s.property("ADBE Transform Group").property("ADBE Position").setValue([L.x + L.w / 2, L.y + L.h / 2]);
                if (L.blur) { var gb = s.property("ADBE Effect Parade").addProperty("ADBE Gaussian Blur 2"); gb.property(1).setValue(L.blur); }
                if (L.shadow) { var ds = s.property("ADBE Effect Parade").addProperty("ADBE Drop Shadow"); ds.property("ADBE Drop Shadow-0002").setValue(12); ds.property("ADBE Drop Shadow-0003").setValue(180); ds.property("ADBE Drop Shadow-0004").setValue(24); ds.property("ADBE Drop Shadow-0005").setValue(L.shadow); }
                counts.shape++;
            } else if (L.kind == "image") {
                var io = new ImportOptions(new File(L.path)); var foot = app.project.importFile(io);
                if (folder) foot.parentFolder = folder;
                var lay = comp.layers.add(foot); lay.name = L.name;
                var sc = Math.max(L.w / foot.width, L.h / foot.height) * 100; // crop to fill
                lay.property("ADBE Transform Group").property("ADBE Scale").setValue([sc, sc]);
                lay.property("ADBE Transform Group").property("ADBE Position").setValue([L.x + L.w / 2, L.y + L.h / 2]);
                var m = lay.property("ADBE Mask Parade").addProperty("ADBE Mask Atom");
                var shape = new Shape(); var k = 100 / sc;
                var cx = foot.width / 2, cy = foot.height / 2, hw = L.w / 2 * k, hh = L.h / 2 * k;
                shape.vertices = [[cx - hw, cy - hh], [cx + hw, cy - hh], [cx + hw, cy + hh], [cx - hw, cy + hh]]; shape.closed = true;
                m.property("ADBE Mask Shape").setValue(shape);
                counts.image++;
            } else if (L.kind == "text") {
                var tl = comp.layers.addBoxText([L.w, L.h + 20], L.upper ? L.text.toUpperCase() : L.text); tl.name = L.name;
                var td = tl.property("ADBE Text Properties").property("ADBE Text Document").value;
                try { td.font = app.fonts.getFontsByFamilyNameAndStyleName(L.family, L.style)[0].postScriptName; } catch (e) { counts.failed.push("font " + L.family + " " + L.style); }
                td.fontSize = L.size; td.fillColor = rgb(L.color); td.applyFill = true;
                td.justification = L.align == "center" ? ParagraphJustification.CENTER_JUSTIFY : ParagraphJustification.LEFT_JUSTIFY;
                tl.property("ADBE Text Properties").property("ADBE Text Document").setValue(td);
                tl.property("ADBE Transform Group").property("ADBE Position").setValue([L.x + L.w / 2, L.y + L.h / 2 + 10]);
                counts.text++;
            }
        } catch (err) { counts.failed.push(L.name + ": " + err.toString()); }
    }
    app.endUndoGroup();
    return { comp: comp.name, layers: comp.numLayers, counts: counts };
}
