import unittest
from gerar_m3u import normalize,parse_data,update_state,playlist,direct_url,classify

C={'id':'canal','name':'Canal com acento Á','logo':'','groups':['Noticias'],'urls':['https://example.org/live.m3u8']}
def result(status):return {'status':status,'selected_url':C['urls'][0] if status=='active' else '', 'video_decoded':status=='active','audio_decoded':status=='active','attempts':[]}
class TestProjeto(unittest.TestCase):
    def test_classificacao_rede_e_reproducao(self):
        for log in ['HTTP error 503 Service Unavailable','A TLS fatal alert has been received.','HTTP error 403 Forbidden','Connection refused']:
            self.assertEqual(classify(0,log,False),'uncertain')
        self.assertEqual(classify(120,'',False),'active')
        self.assertEqual(classify(0,'HTTP error 404 Not Found',False),'failed')
        self.assertEqual(classify(0,'',True),'uncertain')
    def test_seis_falhas_e_tombstone(self):
        state=None
        for n in range(1,9):
            state=update_state(state,{'canal':C},{'canal':result('failed')})
            self.assertEqual(state['channels']['canal']['removed'],n>=6)
            self.assertEqual('Canal com acento' in playlist(state),n<6)
        state=update_state(state,{'canal':C},{'canal':result('active')})
        self.assertFalse(state['channels']['canal']['removed']);self.assertEqual(state['channels']['canal']['failures'],0)
    def test_ativo_zera_falhas(self):
        s=update_state(None,{'canal':C},{'canal':result('failed')})
        s=update_state(s,{'canal':C},{'canal':result('active')})
        self.assertEqual(s['channels']['canal']['failures'],0)
    def test_inconclusivo_e_apagao_preservam(self):
        s=update_state(None,{'canal':C},{'canal':result('failed')})
        for _ in range(8):s=update_state(s,{'canal':C},{'canal':result('uncertain')})
        self.assertEqual(s['channels']['canal']['failures'],1)
        for _ in range(8):s=update_state(s,{'canal':C},{'canal':result('failed')},freeze=True)
        self.assertEqual(s['channels']['canal']['failures'],1)
    def test_ausente_mas_ativo_mantido(self):
        s=update_state(None,{'canal':C},{'canal':result('active')})
        s=update_state(s,{}, {'canal':result('active')})
        self.assertFalse(s['channels']['canal']['removed'])
    def test_ausente_e_inativo_removido(self):
        s=update_state(None,{'canal':C},{'canal':result('active')})
        for _ in range(6):s=update_state(s,{}, {'canal':result('failed')})
        self.assertTrue(s['channels']['canal']['removed'])
    def test_novos(self):
        s=update_state(None,{'canal':C},{'canal':result('active')})
        new={**C,'id':'novo','name':'Novo'}
        s=update_state(s,{'canal':C,'novo':new},{'canal':result('active'),'novo':result('failed')})
        self.assertIn('Novo',playlist(s));self.assertNotIn('Novo',playlist(s,True))
    def test_multicategorias(self):
        c={**C,'groups':['Noticias','Abertos']}
        s=update_state(None,{'canal':c},{'canal':result('active')})
        self.assertEqual(playlist(s).count('#EXTINF:'),2)
        self.assertIn('#EXTSIZE: medium',playlist(s))
    def test_catalogo_e_urls(self):
        data=parse_data('<script>var DATA = {"categories":[{"id":0,"name":"Todos"},{"id":1,"name":"Noticias"}],"channels":[{"id":"x","name":"Nome","categories":[0,1],"url":"https://example.org/x.m3u8"}]};</script>')
        self.assertEqual(normalize(data)['x']['groups'],['Noticias'])
        self.assertEqual(direct_url('javascript:invalid'),'')
    def test_catalogo_rejeita_vazio(self):
        with self.assertRaises(ValueError):normalize({'categories':[],'channels':[]})
        with self.assertRaises(ValueError):parse_data('<html>bloqueado</html>')
if __name__=='__main__':unittest.main()
