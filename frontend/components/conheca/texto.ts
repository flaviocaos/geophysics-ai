import type { TextoConheca } from "./Conheca";

// Texto da página "Conheça este app" (/conheca). Linguagem do dia a dia; a parte técnica fica no README.
// Os números do exemplo saíram do cálculo do próprio app, na data que aparece em "visto".
export const conheca: TextoConheca = {
  nome: 'Geophysics AI', icone: '/conheca/geophysics.svg', logo: '/conheca/ibdia-marca-nome.png',
  cor: '#2f6bc0', corForte: '#8db8f2',
  sobre: 'Aplicativo da GeoAI Platform, programa P01 do IBDIA',
  resumo: 'Transforma medições feitas no terreno em pistas do que existe embaixo do solo.',
  paraQue: [
    'Não dá para ver o que há debaixo da terra, mas dá para medir sinais. Uma rocha pesada puxa um pouco mais. Um minério com ferro mexe com o campo magnético. Solo com água conduz melhor a eletricidade. Uma batida no chão corre mais rápido na rocha dura.',
    'A área que estuda esses sinais se chama geofísica. Os aparelhos dão números brutos, que ainda não dizem muita coisa. O app faz as contas que transformam esses números em gráficos e valores que um especialista consegue interpretar.',
  ],
  quem: [
    { t: 'Estudantes e professores', d: 'de geofísica, geologia e engenharia.' },
    { t: 'Pesquisadores', d: 'que querem uma primeira conta, com o método à vista.' },
    { t: 'Quem recebeu medições de campo', d: 'e quer ver o que elas mostram antes do estudo completo.' },
  ],
  exemplo: {
    pergunta: 'O aparelho apontou um lugar. O corpo enterrado está mesmo ali?',
    numeros: [
      { valor: '158 m', rotulo: 'era a distância entre o sinal mais forte e o lugar certo' },
      { valor: '0 m', rotulo: 'depois da correção feita pelo app' },
    ],
    texto: [
      'O campo magnético da Terra chega inclinado, e isso empurra o sinal para o lado. Quem cavasse no ponto mais forte cavaria no lugar errado. O app desfaz esse desvio, em uma conta chamada redução ao polo.',
      'O exemplo está na aba "Magnetometria". Os dados são simulados: o lugar certo é conhecido de propósito, para dar para conferir a resposta.',
    ],
    visto: 'Conta feita com o cálculo do próprio app em 29/12/2026, na grade de exemplo de 16 por 16 pontos, com 50 metros entre eles.',
  },
  passos: [
    { t: 'Crie um levantamento', d: 'Toque em "+ Novo levantamento", dê um nome e diga onde fica a área.' },
    { t: 'Escolha o tipo de medição e coloque os dados', d: 'São quatro abas: Gravimetria, Magnetometria, Resistividade e Sísmica. Você digita os valores ou abre uma planilha em CSV.' },
    { t: 'Peça o cálculo e leia o resultado', d: 'O app mostra o gráfico, os valores e, junto, o que aquela conta não consegue dizer.' },
  ],
  recebe: [
    { t: 'Gravimetria:', d: 'onde o solo é mais pesado ou mais leve do que o esperado.' },
    { t: 'Magnetometria:', d: 'a posição corrigida do sinal magnético.' },
    { t: 'Resistividade:', d: 'como a passagem de eletricidade muda com a profundidade.' },
    { t: 'Sísmica:', d: 'a velocidade do som em duas camadas e a profundidade entre elas.' },
  ],
  duvidas: [
    { p: 'O app diz se tem água, ouro ou petróleo?', r: 'Não. Ele mostra que há algo diferente em um lugar. Dizer o que é depende de um especialista e, quase sempre, de uma perfuração.' },
    { p: 'Preciso de aparelho?', r: 'Sim, para usar dados seus. O app não mede nada sozinho. Para conhecer, use a grade de exemplo da aba "Magnetometria".' },
    { p: 'Por que a primeira tela demora?', r: 'O servidor desliga quando ninguém usa. Ao abrir, ele leva cerca de um minuto para acordar.' },
    { p: 'Quem vê o que eu cadastro?', r: 'Você e quem administra o app. O acesso é por convite, com e-mail e senha. Mesmo assim, é um protótipo: não coloque dados sigilosos.' },
    { p: 'E a aba Chat?', r: 'Ela ainda está em teste e pode não responder. As contas das outras abas não dependem dela.' },
    { p: 'Qual a diferença para o Geology AI?', r: 'O Geology AI olha o relevo de cima, por mapas. Este trabalha com medições feitas no chão, com aparelhos.' },
  ],
  limites: [
    'É uma pesquisa em fase de protótipo. Não substitui o laudo de um geofísico.',
    'Os cálculos são simples: a sísmica considera só duas camadas planas, e a gravimetria não corrige o efeito de morros e vales próximos.',
    'Perto do equador magnético, a correção magnética fica instável. O app avisa quando isso acontece.',
    'Guarde uma cópia dos seus dados. O banco de dados é provisório e pode ser apagado.',
  ],
  tecnica: 'Cada resultado do app traz o método usado e o que ele não alcança.',
  suite: { url: 'https://geoai-suite.vercel.app/conheca', rotulo: 'Conheça a Suíte Geo AI' },
}
