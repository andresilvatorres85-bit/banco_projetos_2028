// ajustar_textos.jsx — Banco de Projetos, cartilha PLOA 2028
// Deixa o OBJETO (título) e o OBJETIVO de cada página com a MAIOR fonte que
// cabe na moldura. Procura as molduras pelo Rótulo de script ("Objeto" e
// "Justificativa do Objeto"), em todas as páginas do documento aberto.
// Uso: Janela > Utilitários > Scripts > clique duplo em ajustar_textos.jsx
// (copie o arquivo para a pasta "Scripts Panel" do InDesign). Desfazer: Ctrl+Z.
#target indesign
var REGRAS = {"Objeto": [12, 34, 1.14], "Justificativa do Objeto": [8, 20, 1.23]};  // rótulo: [corpo mínimo, corpo máximo, entrelinha/corpo]

function aplicar(texto, corpo, razao) {
    texto.pointSize = corpo;
    texto.leading = Math.round(corpo * razao * 10) / 10;
}

function ajustar(moldura, regra) {
    var texto = moldura.parentStory.texts[0];
    if (texto.contents === "") return false;
    var lo = regra[0], hi = regra[1], melhor = regra[0];
    for (var i = 0; i < 14; i++) {               // busca binária (precisão ~0,01 pt)
        var meio = (lo + hi) / 2;
        aplicar(texto, meio, regra[2]);
        moldura.parentStory.recompose();
        if (moldura.overflows) { hi = meio; } else { melhor = meio; lo = meio; }
    }
    aplicar(texto, Math.floor(melhor * 4) / 4, regra[2]);   // arredonda para 0,25 pt
    moldura.parentStory.recompose();
    return true;
}

function principal() {
    if (app.documents.length === 0) { alert("Abra a cartilha antes de rodar o script."); return; }
    var itens = app.activeDocument.allPageItems, feitos = 0, sobrando = 0;
    for (var i = 0; i < itens.length; i++) {
        var it = itens[i];
        if (!(it instanceof TextFrame) || !REGRAS.hasOwnProperty(it.label)) continue;
        if (ajustar(it, REGRAS[it.label])) { feitos++; if (it.overflows) sobrando++; }
    }
    alert(feitos + " molduras ajustadas." + (sobrando ?
          "\n" + sobrando + " ainda não cabem no corpo mínimo: revise o texto." : ""));
}

app.doScript(principal, ScriptLanguage.JAVASCRIPT, undefined,
             UndoModes.ENTIRE_SCRIPT, "Ajustar Objeto e Objetivo");
