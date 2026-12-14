#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Aplica as alterações solicitadas nos dois arquivos-fonte do NH Manager 2027.

Uso:
  1. Coloque este arquivo na pasta que contém os dois .txt do projeto.
  2. Execute: python aplicar_patches_nh.py
  3. O programa cria backups .bak e grava os arquivos atualizados.

O patch é intencionalmente estrito: se a versão dos arquivos não corresponder
à versão analisada, aborta sem gravar nada.
"""
from pathlib import Path
import sys

GAME_PATH = Path("gamedatnhmanager2027textobasedojogo.txt")
MATCH_PATH = Path("partidadonhmanager20272D2D.txt")


def replace_once(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{label}: esperava 1 ocorrência exata, encontrei {count}.")
    return text.replace(old, new, 1)


def replace_nth(text: str, old: str, new: str, nth: int, label: str) -> str:
    start = 0
    pos = -1
    for _ in range(nth):
        pos = text.find(old, start)
        if pos < 0:
            raise RuntimeError(f"{label}: não encontrei a ocorrência {nth}.")
        start = pos + len(old)
    return text[:pos] + new + text[pos + len(old):]


def patch_game_data(text: str) -> str:
    # EP: remover idade, gestão do elenco, táticas e desenvolvimento.
    text = replace_once(
        text,
        '\t\t"qualidade": 88, "reputacao": 91, "experiencia": 90,\n'
        '\t\t"taticas": 86, "gestao_elenco": 89, "desenvolvimento": 84,\n'
        '\t\t"nacionalidade": "Espanhola", "idade": 52,',
        '\t\t"qualidade": 88, "reputacao": 91, "experiencia": 90,\n'
        '\t\t"nacionalidade": "Espanhola",',
        "cadastro inicial EP",
    )

    # MGA: remover os mesmos quatro campos.
    text = replace_once(
        text,
        '\t\t"qualidade": 78, "reputacao": 76, "experiencia": 80,\n'
        '\t\t"taticas": 79, "gestao_elenco": 77, "desenvolvimento": 78,\n'
        '\t\t"nacionalidade": "Brasileira", "idade": 47,',
        '\t\t"qualidade": 78, "reputacao": 76, "experiencia": 80,\n'
        '\t\t"nacionalidade": "Brasileira",',
        "cadastro inicial MGA",
    )

    # Corrigir também o banco legado de treinadores iniciais, se essa função for usada.
    start = text.find("func aplicar_atributos_treinadores_iniciais() -> void:")
    end = text.find("func obter_atributos_treinador_clube(", start)
    if start < 0 or end < 0:
        raise RuntimeError("Não localizei aplicar_atributos_treinadores_iniciais().")

    new_function = '''func aplicar_atributos_treinadores_iniciais() -> void:
\tfor id_clube in ATRIBUTOS_TREINADORES_INICIAIS.keys():
\t\tif not times.has(id_clube):
\t\t\tcontinue
\t\tvar dados_clube: Dictionary = times[id_clube]
\t\tvar nome: String = str(dados_clube.get("treinador", "")).strip_edges()
\t\tif nome.is_empty():
\t\t\tcontinue
\t\tif not banco_atributos_treinadores.has(nome):
\t\t\tvar atributos: Dictionary = ATRIBUTOS_TREINADORES_INICIAIS[id_clube].duplicate(true)
\t\t\tatributos["id"] = "TEC_" + id_clube
\t\t\tatributos["nome"] = nome
\t\t\tatributos["clube_id"] = id_clube
\t\t\tatributos["status"] = "empregado"
\t\t\tbanco_atributos_treinadores[nome] = atributos
\t\tvar atributos_treinador: Dictionary = banco_atributos_treinadores[nome].duplicate(true)
\t\tif id_clube in ["EP", "MGA"]:
\t\t\tfor campo_removido in ["idade", "gestao_elenco", "taticas", "desenvolvimento"]:
\t\t\t\tatributos_treinador.erase(campo_removido)
\t\tbanco_atributos_treinadores[nome] = atributos_treinador
\t\tdados_clube["treinador_dados"] = atributos_treinador.duplicate(true)
\t\ttimes[id_clube] = dados_clube


'''
    text = text[:start] + new_function + text[end:]

    # Remover também os valores antigos salvos nos DataPacks, sem mexer nos demais clubes.
    text = replace_once(
        text,
        '\tvar times_salvos: Variant = dados.get("times", {})\n\n'
        '\tif times_salvos is Dictionary:\n'
        '\t\ttimes = times_salvos.duplicate(true)\n'
        '\telse:\n'
        '\t\ttimes = {}\n',
        '\tvar times_salvos: Variant = dados.get("times", {})\n\n'
        '\tif times_salvos is Dictionary:\n'
        '\t\ttimes = times_salvos.duplicate(true)\n'
        '\telse:\n'
        '\t\ttimes = {}\n\n'
        '\t# Migração de saves: limpa campos antigos dos perfis iniciais de EP e MGA.\n'
        '\tfor id_clube_sem_atributos in ["EP", "MGA"]:\n'
        '\t\tvar dados_clube_salvos: Variant = times.get(id_clube_sem_atributos, {})\n'
        '\t\tif not (dados_clube_salvos is Dictionary):\n'
        '\t\t\tcontinue\n'
        '\t\tvar dados_clube_limpos: Dictionary = dados_clube_salvos\n'
        '\t\tvar treinador_dados_salvos: Variant = dados_clube_limpos.get("treinador_dados", {})\n'
        '\t\tif treinador_dados_salvos is Dictionary:\n'
        '\t\t\tvar treinador_dados_limpos: Dictionary = treinador_dados_salvos.duplicate(true)\n'
        '\t\t\tfor campo_removido in ["idade", "gestao_elenco", "taticas", "desenvolvimento"]:\n'
        '\t\t\t\ttreinador_dados_limpos.erase(campo_removido)\n'
        '\t\t\tdados_clube_limpos["treinador_dados"] = treinador_dados_limpos\n'
        '\t\t\ttimes[id_clube_sem_atributos] = dados_clube_limpos\n',
        "migração de saves dos DataPacks",
    )
    return text


def patch_match(text: str) -> str:
    # Estado tático independente do adversário.
    text = replace_once(
        text,
        'var pressao: String = "Normal"',
        'var pressao: String = "Normal"\n\n'
        '# Configuração tática independente do adversário.\n'
        'var formacao_adversario: String = "4-3-3"\n'
        'var mentalidade_adversario: String = "Equilibrada"\n'
        'var pressao_adversario: String = "Normal"\n'
        'var perfil_treinador_adversario: Dictionary = {}\n'
        'var qualidade_treinador_adversario: int = 60\n'
        'var experiencia_treinador_adversario: int = 5\n'
        'var estilo_treinador_adversario: String = "Equilibrado"',
        "variáveis de tática adversária",
    )
    text = replace_once(
        text,
        '\tif jogo_carregado:\n\t\tcarregar_dados_arbitro()',
        '\tif jogo_carregado:\n\t\tcarregar_dados_arbitro()\n\t\tconfigurar_taticas_adversario()',
        "inicialização tática no _ready",
    )

    # Perfil inicial vem do banco mestre de treinadores já existente no GameDat.
    anchor = "func obter_nome_time(id_time: String) -> String:"
    if text.count(anchor) != 1:
        raise RuntimeError("Não localizei o ponto de inserção das funções de IA.")
    functions = '''func configurar_taticas_adversario() -> void:
\tformacao_adversario = "4-3-3"
\tmentalidade_adversario = "Equilibrada"
\tpressao_adversario = "Normal"
\tperfil_treinador_adversario.clear()
\tqualidade_treinador_adversario = 60
\texperiencia_treinador_adversario = 5
\testilo_treinador_adversario = "Equilibrado"
\tif id_adversario.is_empty():
\t\treturn
\tif Gamedat.has_method("inicializar_treinadores_clubes"):
\t\tGamedat.call("inicializar_treinadores_clubes")
\tif Gamedat.has_method("_obter_perfil_treinador_clube"):
\t\tvar perfil_valor: Variant = Gamedat.call("_obter_perfil_treinador_clube", id_adversario)
\t\tif perfil_valor is Dictionary:
\t\t\tperfil_treinador_adversario = perfil_valor.duplicate(true)
\tvar dados_time: Dictionary = Gamedat.times.get(id_adversario, {})
\tqualidade_treinador_adversario = clampi(int(perfil_treinador_adversario.get("qualidade", dados_time.get("treinador_qualidade", 60))), 40, 95)
\texperiencia_treinador_adversario = maxi(0, int(perfil_treinador_adversario.get("experiencia", dados_time.get("treinador_experiencia", 5))))
\testilo_treinador_adversario = str(perfil_treinador_adversario.get("estilo", dados_time.get("treinador_estilo", "Equilibrado"))).strip_edges()
\tmatch estilo_treinador_adversario:
\t\t"Ofensivo":
\t\t\tformacao_adversario = "4-3-3"
\t\t\tmentalidade_adversario = "Ofensiva"
\t\t\tpressao_adversario = "Normal"
\t\t"Pressionante":
\t\t\tformacao_adversario = "4-3-3"
\t\t\tmentalidade_adversario = "Ofensiva"
\t\t\tpressao_adversario = "Alta"
\t\t"Defensivo":
\t\t\tformacao_adversario = "4-4-2"
\t\t\tmentalidade_adversario = "Defensiva"
\t\t\tpressao_adversario = "Baixa"
\t\t"Desenvolvedor":
\t\t\tformacao_adversario = "3-5-2"
\t\t\tmentalidade_adversario = "Equilibrada"
\t\t\tpressao_adversario = "Normal"
\t\t_:
\t\t\tformacao_adversario = "4-4-2"
\t\t\tmentalidade_adversario = "Equilibrada"
\t\t\tpressao_adversario = "Normal"


func atualizar_tatica_adversario() -> void:
\tif not partida_iniciada or partida_finalizada or id_adversario.is_empty():
\t\treturn
\tvar capacidade_tatica: float = clampf(float(qualidade_treinador_adversario) * 0.75 + minf(float(experiencia_treinador_adversario), 60.0) * 0.40, 40.0, 95.0)
\tvar minuto_reacao: int = clampi(76 - roundi((capacidade_tatica - 60.0) * 0.32), 60, 82)
\tvar diferenca_gols: int = gols_adversario - gols_usuario
\tvar nova_formacao: String = formacao_adversario
\tvar nova_mentalidade: String = mentalidade_adversario
\tvar nova_pressao: String = pressao_adversario
\tif diferenca_gols <= -2 and minuto_atual >= maxi(40, minuto_reacao - 8):
\t\tnova_formacao = "2-4-4"
\t\tnova_mentalidade = "Ofensiva"
\t\tnova_pressao = "Alta"
\telif diferenca_gols < 0 and minuto_atual >= minuto_reacao:
\t\tnova_formacao = "2-4-4" if qualidade_treinador_adversario >= 78 and minuto_atual >= 70 else "4-3-3"
\t\tnova_mentalidade = "Ofensiva"
\t\tnova_pressao = "Alta" if qualidade_treinador_adversario >= 70 else "Normal"
\telif diferenca_gols >= 2 and minuto_atual >= minuto_reacao + 2:
\t\tnova_formacao = "6-4-0"
\t\tnova_mentalidade = "Defensiva"
\t\tnova_pressao = "Baixa"
\telif diferenca_gols > 0 and minuto_atual >= minuto_reacao + 5:
\t\tnova_formacao = "4-4-2"
\t\tnova_mentalidade = "Defensiva"
\t\tnova_pressao = "Baixa" if minuto_atual >= 78 else "Normal"
\telif formacao == "2-4-4" and minuto_atual >= 38:
\t\tnova_formacao = "3-5-2"
\t\tnova_mentalidade = "Equilibrada"
\t\tnova_pressao = "Alta"
\telif diferenca_gols == 0 and minuto_atual >= 80:
\t\tif estilo_treinador_adversario in ["Ofensivo", "Pressionante"] or qualidade_treinador_adversario >= 78:
\t\t\tnova_formacao = "2-4-4"
\t\t\tnova_mentalidade = "Ofensiva"
\t\t\tnova_pressao = "Alta"
\t\telse:
\t\t\tnova_formacao = "4-3-3"
\t\t\tnova_mentalidade = "Ofensiva"
\t\t\tnova_pressao = "Normal"
\telse:
\t\treturn
\tif nova_formacao == formacao_adversario and nova_mentalidade == mentalidade_adversario and nova_pressao == pressao_adversario:
\t\treturn
\tformacao_adversario = nova_formacao
\tmentalidade_adversario = nova_mentalidade
\tpressao_adversario = nova_pressao
\trecalcular_bases()
\trecalcular_forcas()
\tmensagem = "O treinador de " + nome_adversario + " ajustou a equipe: " + formacao_adversario + ", mentalidade " + mentalidade_adversario.to_lower() + " e pressão " + pressao_adversario.to_lower() + "."
\tatualizar_interface()


'''
    text = text.replace(anchor, functions + anchor, 1)

    # A formação do adversário é usada na escalação, avaliação de elenco e posicionamento.
    old_formation = 'var formacao_time: String = formacao if id_time == id_usuario else "4-3-3"'
    text = replace_nth(text, old_formation,
                       'var formacao_time: String = formacao if id_time == id_usuario else formacao_adversario',
                       1, "formação para escalação adversária")
    text = replace_nth(text, old_formation,
                       'var formacao_time: String = formacao if id_time == id_usuario else formacao_adversario',
                       1, "formação para cálculo de força adversária")
    text = replace_once(
        text,
        'bases_usuario = gerar_formacao(formacao, not usuario_ataca_direita)\n\n\tbases_adversarios = gerar_formacao("4-3-3", usuario_ataca_direita)',
        'bases_usuario = gerar_formacao(formacao, not usuario_ataca_direita)\n\n\tbases_adversarios = gerar_formacao(formacao_adversario, usuario_ataca_direita)',
        "posicionamento da equipe adversária",
    )

    # A movimentação leva em conta a mentalidade selecionada pelo treinador de cada time.
    text = replace_once(
        text,
        '\tif time_usuario:\n\t\tmatch mentalidade:\n\t\t\t"Ofensiva":\n\t\t\t\talvo.x += dir * 0.035\n\t\t\t"Defensiva":\n\t\t\t\talvo.x -= dir * 0.035',
        '\tvar mentalidade_time: String = mentalidade if time_usuario else mentalidade_adversario\n'
        '\tmatch mentalidade_time:\n'
        '\t\t"Ofensiva":\n\t\t\talvo.x += dir * 0.035\n'
        '\t\t"Defensiva":\n\t\t\talvo.x -= dir * 0.035',
        "mentalidade durante o movimento",
    )
    pressure_line = 'var nivel: String = pressao if time_usuario else "Normal"'
    text = replace_nth(text, pressure_line,
                       'var nivel: String = pressao if time_usuario else pressao_adversario',
                       1, "pressão adversária na marcação")
    text = replace_nth(text, pressure_line,
                       'var nivel: String = pressao if time_usuario else pressao_adversario',
                       1, "pressão adversária no perseguidor")

    # O 2-4-4 também deixa espaços quando adotado pelo adversário.
    text = replace_once(
        text,
        '\t\tif time_usuario and sem_a_bola and formacao_244_expoe_a_defesa():',
        '\t\tif sem_a_bola and equipe_expoe_a_defesa_244(time_usuario):',
        "vulnerabilidade defensiva do 2-4-4",
    )
    f_start = text.find("func formacao_244_expoe_a_defesa() -> bool:")
    f_end = text.find("func iniciar_intervalo()", f_start)
    if f_start < 0 or f_end < 0:
        raise RuntimeError("Não localizei o bloco de vulnerabilidade do 2-4-4.")
    replacement = '''func formacao_244_expoe_a_defesa() -> bool:
\treturn formacao == "2-4-4" and partida_iniciada and not partida_finalizada


func equipe_expoe_a_defesa_244(time_usuario: bool) -> bool:
\tif not partida_iniciada or partida_finalizada:
\t\treturn false
\treturn formacao == "2-4-4" if time_usuario else formacao_adversario == "2-4-4"


'''
    text = text[:f_start] + replacement + text[f_end:]

    # O time que defende usa sua própria pressão e mentalidade para disputar a bola.
    t_start = text.find("func chance_desarme_por_segundo(")
    t_end = text.find("func tentar_desarme(", t_start)
    if t_start < 0 or t_end < 0:
        raise RuntimeError("Não localizei a função de chance de desarme.")
    tackle = '''func chance_desarme_por_segundo(defensor_usuario: bool, portador_usuario: bool) -> float:
\tvar chance: float = 0.60
\tvar pressao_defensor: String = pressao if defensor_usuario else pressao_adversario
\tvar mentalidade_defensor: String = mentalidade if defensor_usuario else mentalidade_adversario
\tmatch pressao_defensor:
\t\t"Alta":
\t\t\tchance = 1.30
\t\t"Baixa":
\t\t\tchance = 0.60
\tif mentalidade_defensor == "Defensiva":
\t\tchance += 0.20
\tvar diferenca: float = forca_defesa_do(defensor_usuario) - forca_ataque_do(portador_usuario)
\tchance *= clampf(1.0 + diferenca / 150.0, 0.7, 1.35)
\treturn chance


'''
    text = text[:t_start] + tackle + text[t_end:]

    # Mentalidade do time com a posse altera as decisões de passe/chute.
    d_start = text.find("func decidir_jogada(")
    d_end = text.find("func executar_passe_circulacao_inicio(", d_start)
    if d_start < 0 or d_end < 0:
        raise RuntimeError("Não localizei decidir_jogada().")
    decision = text[d_start:d_end]
    decision = replace_once(
        decision,
        '\tvar pos_portador: String = str(dados_portador.get("pos", "")).strip_edges().to_upper()',
        '\tvar pos_portador: String = str(dados_portador.get("pos", "")).strip_edges().to_upper()\n'
        '\tvar mentalidade_time: String = mentalidade if posse_usuario else mentalidade_adversario',
        "mentalidade do time em posse",
    )
    decision = replace_once(
        decision,
        '\tvar adversario_explora_244: bool = (not posse_usuario and formacao_244_expoe_a_defesa())',
        '\tvar formacao_defensora: String = formacao_adversario if posse_usuario else formacao\n'
        '\tvar adversario_explora_244: bool = formacao_defensora == "2-4-4"',
        "formação defensora explorada",
    )
    decision = decision.replace('if posse_usuario and mentalidade == "Ofensiva":',
                                'if mentalidade_time == "Ofensiva":')
    decision = decision.replace('elif posse_usuario and mentalidade == "Defensiva":',
                                'elif mentalidade_time == "Defensiva":')
    text = text[:d_start] + decision + text[d_end:]

    # Pressão influencia a interceptação do time que está sem a bola.
    text = replace_once(
        text,
        '\tif not passador_usuario:\n'
        '\t\tmatch pressao:\n'
        '\t\t\t"Alta":\n'
        '\t\t\t\tchance_interceptar += 0.10\n'
        '\t\t\t"Baixa":\n'
        '\t\t\t\tchance_interceptar -= 0.015',
        '\tvar pressao_defensora: String = pressao_adversario if passador_usuario else pressao\n'
        '\tmatch pressao_defensora:\n'
        '\t\t"Alta":\n'
        '\t\t\tchance_interceptar += 0.10\n'
        '\t\t"Baixa":\n'
        '\t\t\tchance_interceptar -= 0.015',
        "pressão na interceptação",
    )

    # Reavalia o treinador adversário no relógio da partida.
    text = replace_once(
        text,
        '\tminuto_atual += 1\n\tsegundo_atual = 0\n\t_registrar_minutos_atuacao_em_campo(1)',
        '\tminuto_atual += 1\n\tsegundo_atual = 0\n\t_registrar_minutos_atuacao_em_campo(1)\n\tatualizar_tatica_adversario()',
        "chamada tática a cada minuto",
    )
    return text


def validate(game: str, match: str) -> None:
    table_start = game.find('const ATRIBUTOS_TREINADORES_INICIAIS: Dictionary = {')
    table_end = game.find('\n}\n\n\nfunc aplicar_atributos_treinadores_iniciais', table_start)
    if table_start < 0 or table_end < 0:
        raise RuntimeError("Não consegui validar a tabela de treinadores iniciais.")
    table = game[table_start:table_end]

    def entry(club: str, next_club: str) -> str:
        a = table.find(f'"{club}": {{')
        b = table.find(f'"{next_club}": {{', a)
        if a < 0 or b < 0:
            raise RuntimeError(f"Não encontrei as entradas {club}/{next_club} na tabela.")
        return table[a:b]

    fields = ['"idade"', '"gestao_elenco"', '"taticas"', '"desenvolvimento"']
    ep = entry("EP", "BOT")
    mga = entry("MGA", "RSI")
    if not all(k not in ep for k in fields):
        raise RuntimeError("Validação EP falhou: ainda há um dos quatro campos removidos.")
    if not all(k not in mga for k in fields):
        raise RuntimeError("Validação MGA falhou: ainda há um dos quatro campos removidos.")

    required = [
        "func configurar_taticas_adversario()",
        "func atualizar_tatica_adversario()",
        "gerar_formacao(formacao_adversario, usuario_ataca_direita)",
        "equipe_expoe_a_defesa_244(time_usuario)",
        "pressao if time_usuario else pressao_adversario",
        "mentalidade if time_usuario else mentalidade_adversario",
        "atualizar_tatica_adversario()",
    ]
    for marker in required:
        if marker not in match:
            raise RuntimeError(f"Validação da IA adversária falhou: falta {marker!r}.")


def main() -> int:
    if not GAME_PATH.is_file() or not MATCH_PATH.is_file():
        print("ERRO: não encontrei os dois arquivos .txt na pasta atual.")
        print("Coloque aplicar_patches_nh.py ao lado destes arquivos:")
        print(f"- {GAME_PATH.name}\n- {MATCH_PATH.name}")
        return 2

    # Preserve os finais de linha originais dos arquivos.
    game_raw = GAME_PATH.read_bytes()
    match_raw = MATCH_PATH.read_bytes()
    game_eol = "\r\n" if b"\r\n" in game_raw else "\n"
    match_eol = "\r\n" if b"\r\n" in match_raw else "\n"
    game_text = game_raw.decode("utf-8-sig").replace("\r\n", "\n")
    match_text = match_raw.decode("utf-8-sig").replace("\r\n", "\n")

    try:
        new_game = patch_game_data(game_text)
        new_match = patch_match(match_text)
        validate(new_game, new_match)
    except Exception as exc:
        print("PATCH CANCELADO. Nenhum arquivo foi alterado.")
        print(f"Motivo: {exc}")
        print("Possível causa: os arquivos são de uma versão diferente da analisada.")
        return 3

    # Cria backups antes da gravação. Só escreve após todas as validações.
    game_backup = GAME_PATH.with_suffix(GAME_PATH.suffix + ".bak")
    match_backup = MATCH_PATH.with_suffix(MATCH_PATH.suffix + ".bak")
    if game_backup.exists() or match_backup.exists():
        print("PATCH CANCELADO: já existe um arquivo .bak. Renomeie-o para não sobrescrever backup anterior.")
        return 4
    game_backup.write_bytes(game_raw)
    match_backup.write_bytes(match_raw)

    try:
        GAME_PATH.write_bytes(new_game.replace("\n", game_eol).encode("utf-8"))
        MATCH_PATH.write_bytes(new_match.replace("\n", match_eol).encode("utf-8"))
    except Exception:
        # Se uma gravação falhar, restaura ambos os originais.
        GAME_PATH.write_bytes(game_raw)
        MATCH_PATH.write_bytes(match_raw)
        raise

    print("PATCH APLICADO E VALIDADO.")
    print(f"Atualizado: {GAME_PATH.name}")
    print(f"Backup:     {game_backup.name}")
    print(f"Atualizado: {MATCH_PATH.name}")
    print(f"Backup:     {match_backup.name}")
    print("Observação: a sintaxe ainda precisa ser testada no Godot 4.7.2.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
