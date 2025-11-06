import re
import pandas as pd
import sys
import os
import unicodedata

# garante que o projeto seja importável quando rodar com -m
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

from src.bot.utils.LoggerManager import LoggerManager

logger = LoggerManager()


class Declaracao:
    """
    Representa uma declaração normalizada vinda do Excel.
    """
    def __init__(
        self,
        linha_excel,
        cnpj,
        razao_social,
        data_prestacao,
        servico,
        cod_atv,
        numero_nota,
        serie_nota,
        valor_servico,
        discriminacao,
        municipio,
        uf,
        cep,
        numero_end
    ):
        try:
            self.linha_excel = linha_excel

            # ⚙️ Nova lógica — agora retorna número e tipo
            self.cnpj, self.tipo_documento = self._formatar_cnpj_cpf(cnpj)

            self.razao_social = (str(razao_social) if razao_social is not None else "").strip().upper()
            self.data_prestacao = self._formatar_data(data_prestacao)
            self.servico = (str(servico) if servico is not None else "").strip()
            self.cod_atv = (str(cod_atv) if cod_atv is not None else "").strip()
            self.numero_nota = (str(numero_nota) if numero_nota is not None else "").strip()
            self.serie_nota = (str(serie_nota) if serie_nota is not None else "").strip()
            self.valor_servico = self._parse_valor(valor_servico)
            self.discriminacao = (str(discriminacao) if discriminacao is not None else "").strip()
            self.municipio = (str(municipio) if municipio is not None else "").strip().title()
            self.uf = (str(uf) if uf is not None else "").strip().upper()
            self.cep = (str(cep) if cep is not None else "").strip().upper()
            self.numero_end = (str(numero_end) if numero_end is not None else "").strip().upper()

        except Exception as e:
            logger.error(f"Erro ao criar Declaracao: {e}")
            raise


    def _formatar_cnpj_cpf(self, valor):
        """
        Detecta se o valor é CNPJ ou CPF e faz a validação básica.
        Retorna uma tupla: (documento_formatado, tipo_documento)
        """
        if not valor or pd.isna(valor):
            raise ValueError("Campo CNPJ/CPF vazio ou inválido.")

        raw = re.sub(r"\D", "", str(valor))  # remove tudo que não for número

        if len(raw) == 14:
            return self._validar_cnpj(raw), "cnpj"
        elif len(raw) == 11:
            return self._validar_cpf(raw), "cpf"
        else:
            raise ValueError(f"CNPJ/CPF com tamanho inválido ({len(raw)} dígitos): {valor}")

        
    def _validar_cnpj(self, cnpj):
        """
        Faz uma validação básica de CNPJ (dígitos válidos e não repetidos).
        """
        if len(cnpj) != 14 or not cnpj.isdigit():
            raise ValueError(f"CNPJ inválido: {cnpj}")

        if cnpj in (c * 14 for c in "0123456789"):
            raise ValueError(f"CNPJ inválido (sequência repetida): {cnpj}")

        return cnpj  # opcionalmente, você poderia formatar como 00.000.000/0000-00

    def _validar_cpf(self, cpf):
        """
        Faz uma validação básica de CPF (dígitos válidos e não repetidos).
        """
        if len(cpf) != 11 or not cpf.isdigit():
            raise ValueError(f"CPF inválido: {cpf}")

        if cpf in (c * 11 for c in "0123456789"):
            raise ValueError(f"CPF inválido (sequência repetida): {cpf}")

        # cálculo dos dígitos verificadores (validação oficial)
        def calc_digito(digs):
            s = sum(int(d) * w for d, w in zip(digs, range(len(digs) + 1, 1, -1)))
            r = (s * 10) % 11
            return str(r if r < 10 else 0)

        if calc_digito(cpf[:9]) != cpf[9] or calc_digito(cpf[:10]) != cpf[10]:
            raise ValueError(f"CPF inválido: {cpf}")

        return cpf  # opcionalmente, formatar como 000.000.000-00

    def _formatar_data(self, data_str):
        """
        Converte uma string de data em qualquer formato para o formato DD/MM/AAAA.
        """
        if not data_str or pd.isna(data_str):
            logger.warning("Data de prestação vazia, retornando string vazia.")
            return ""
        try:
            # pd.to_datetime é flexível e consegue ler a maioria dos formatos
            data_obj = pd.to_datetime(data_str)
            # Formata para o padrão brasileiro
            return data_obj.strftime('%d/%m/%Y')
        except (ValueError, TypeError):
            logger.warning(f"Não foi possível converter a data '{data_str}'. Usando como está.")
            # Se falhar, retorna a string original para não quebrar o processo
            return str(data_str).strip()

    def _parse_valor(self, valor):
        # Se o valor já for um número (int ou float), apenas o retorna.
        if isinstance(valor, (int, float)):
            return float(valor)
        
        # Se for uma string, trata os formatos de moeda.
        if isinstance(valor, str):
            try:
                # Remove espaços, R$, etc. e depois substitui a última vírgula/ponto por um ponto decimal.
                # Isso lida com "1.234,56" e "1,234.56"
                valor_limpo = "".join(filter(lambda char: char.isdigit() or char in ',.', str(valor)))
                if ',' in valor_limpo and '.' in valor_limpo:
                    # Se ambos existem, remove o que vem primeiro (milhares)
                    if valor_limpo.rfind('.') > valor_limpo.rfind(','):
                        valor_limpo = valor_limpo.replace(',', '') # Formato 1,234.56
                    else:
                        valor_limpo = valor_limpo.replace('.', '') # Formato 1.234,56
                
                # Substitui a vírgula decimal por ponto para conversão
                valor_limpo = valor_limpo.replace(',', '.')
                return float(valor_limpo)
            except (ValueError, TypeError):
                logger.warning(f"Não foi possível converter o valor '{valor}' para número. Usando 0.0.")
                return 0.0
        
        # Se não for nem número nem string, retorna 0.0
        logger.warning(f"Tipo de valor inesperado: '{type(valor)}'. Usando 0.0.")
        return 0.0

class ExcelReader:
    def __init__(self, caminho_arquivo, layout='layout1', dry_run=False):
        self.caminho_arquivo = caminho_arquivo
        self.layout = layout
        self.dry_run = dry_run

    def ler(self):
        logger.info(f"Iniciando leitura do arquivo > {self.caminho_arquivo} com layout {self.layout}")
        try:
            if self.layout == 'layout1':
                df, declaracoes = self._ler_layout1()
            elif self.layout == 'layout2':
                df, declaracoes = self._ler_layout2()
            elif self.layout == 'layout3':
                df, declaracoes = self._ler_layout3()
            else:
                raise ValueError(f"Layout {self.layout} não suportado.")

            logger.info(f"Leitura finalizada. Total de declarações lidas: {len(declaracoes)}")

            if self.dry_run:
                logger.info("Dry-run ativado. Exibindo declarações normalizadas:")
                for d in declaracoes:
                    logger.info(d)
                return None, []

            return df, declaracoes

        except Exception as e:
            logger.error(f"Erro ao ler o Excel: {e}")
            raise

    def _preparar_dataframe(self):
        # Lê tudo como string para evitar conversões automáticas estranhas
        df = pd.read_excel(self.caminho_arquivo, dtype=str)

        # Normaliza os nomes das colunas:
        # strip, lower, remove acentos, troca espaços por _, remove pontuação e unifica underscores
        cols = (
            df.columns
            .str.strip()
            .str.lower()
            .map(lambda x: ''.join(
                c for c in unicodedata.normalize('NFKD', str(x)) if not unicodedata.combining(c)
            ))
            .str.replace(" ", "_", regex=False)
            .str.replace(r"\W+", "_", regex=True)     # substitui caracteres não-alfanuméricos por _
            .str.replace(r"_+", "_", regex=True)      # unifica underscores duplicados
            .str.strip("_")
        )
        df.columns = cols
        logger.info(f"Colunas normalizadas: {df.columns.tolist()}")
        return df

    def _get_cell(self, row, col, default=""):
        """
        Safe-get para Series (row). Retorna default se value for NaN / None / vazio.
        """
        val = row.get(col, default)
        if pd.isna(val):
            return default
        v = str(val).strip()
        return v if v != "" else default

    def _ler_layout1(self):
        """
        Layout 1: mapeamento conforme o Excel que você já compartilhou.
        Campos esperados (após normalização): 
        - cnpjcpf, fornecedor, dt_emissao, natureza_operacao, no_nota, valor, municipio, uf, cod_ativ (opcional)
        """
        df = self._preparar_dataframe()
        logger.info(f"✅ Colunas detectadas no Excel: {list(df.columns)}")
        declaracoes = []

        for idx, row in df.iterrows():
            try:
                # pega cada coluna de forma segura (caso não exista, retorna "")
                cnpj = self._get_cell(row, "cnpjcpf", "")
                razao = self._get_cell(row, "fornecedor", "")
                data_prest = self._get_cell(row, "dt_emissao", "")
                servico = self._get_cell(row, "natureza_operacao", "")
                cod_atv = self._get_cell(row, "cod_ativ", "") or self._get_cell(row, "cod_atividade", "")
                numero_nota = self._get_cell(row, "no_nota", "")
                serie_nota = self._get_cell(row, "serie", "") or self._get_cell(row, "serie_nota", "")
                valor = self._get_cell(row, "valor", "0")
                discriminacao = self._get_cell(row, "discriminacao", "") or self._get_cell(row, "discriminacao_servico", "")
                municipio = self._get_cell(row, "municipio", "")
                uf = self._get_cell(row, "uf", "")
                cep = self._get_cell(row, "cep", "")
                numero_end = self._get_cell(row, "numero_end", "") or self._get_cell(row, "numero", "")

                declaracao = Declaracao(
                    linha_excel=idx,
                    cnpj=cnpj,
                    razao_social=razao,
                    data_prestacao=data_prest,
                    servico=servico,
                    cod_atv=cod_atv,
                    numero_nota=numero_nota,
                    serie_nota=serie_nota,
                    valor_servico=valor,
                    discriminacao=discriminacao,
                    municipio=municipio,
                    uf=uf,
                    cep=cep,
                    numero_end=numero_end
                )
                logger.info(f"Linha {idx+2} processada com sucesso: {declaracao}")
                declaracoes.append(declaracao)
            except Exception as e:
                logger.error(f"Erro na linha {idx+2} do Excel: {e}")  # +2 considerando cabeçalho
                # não re-raise: continua processando próximas linhas
        return df, declaracoes

    def _ler_layout2(self):
        # esqueleto para o layout2 (implemente quando enviar o exemplo)
        raise NotImplementedError("Leitura do layout2 ainda não implementada.")

    def _ler_layout3(self):
        # esqueleto para o layout3 (implemente quando enviar o exemplo)
        raise NotImplementedError("Leitura do layout3 ainda não implementada.")


if __name__ == "__main__":
    # Ajuste o caminho abaixo conforme sua máquina
    caminho_arquivo = r"Caminho do arquivo .xlsx"
    reader = ExcelReader(caminho_arquivo, layout="layout1", dry_run=False)
    _, declaracoes = reader.ler()

    for d in declaracoes:
        print(d)
