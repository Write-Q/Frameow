"""Real project storage and graph. The recording writer is a model substitute."""
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.data_agent import CharacterEmbedding
from app.data_embedding import DataSettings
from app.database import ROOT
from app.main import create_app
from tests.test_creator_kit import KIT, load_importer
from tests.test_story import STORY
from tests.test_writer_module import CreativeModel


def submit(client, project, action, **extra):
    return client.post('/api/projects/' + project['id'] + '/resume', json=dict(
        version=project['state']['version'], interrupt_id=project['interrupt']['id'],
        action=action, **extra))


LIB = '/api/knowledge/libraries'


def library(client, name, text=''):
    created = client.post(LIB, json={'name': name})
    assert created.status_code == 201, created.text
    key = created.json()['id']
    if text:
        ingest(client, LIB + '/' + key, text)
    return key


def ingest(client, base, text):
    response = client.post(base + '/sources', json=dict(title='产品手册', body=text))
    assert response.status_code == 200, response.text
    return response.json()['version_id']


def session(url, writer):
    return TestClient(create_app(database_url=url, provider=writer, data_settings=DataSettings(model='hash')))


def test_selected_library_from_first_idea_to_draft(database_url):
    class Guided(CreativeModel):
        def generate(self, task, payload, schema):
            result, usage = super().generate(task, payload, schema)
            if task == 'compose':
                result['draft'] += payload['project_evidence'][0]['quote']
            return result, usage

    writer = Guided(idea=True)
    with session(database_url, writer) as client:
        a = library(client, '声音设计', '耳机初版只提供海浪声。')
        b = library(client, '摄影', '耳机侧面是琥珀色。')
        c = library(client, '未选', '耳机绝密材料。')
        assert client.post(LIB, json={'name': ' 摄影 '}).status_code == 409
        assert len(client.get(LIB).json()) == 3
        card = dict(library_ids=[a, b], priority='耳机', style='自然光', checks='核对颜色')
        p = client.post('/api/projects', json=dict(story='耳机广告', knowledge=card)).json()
        assert p['state']['status'] == 'awaiting_direction', p
        assert writer.calls == ['extract', 'brainstorm']
        assert 'project_evidence' not in writer.payloads[0][1]
        first = p['state']['writer_history'][0]
        assert [r['library_id'] for r in first['references']] == [a, b]
        assert writer.payloads[1][1]['project_evidence'] == first['references']
        vid = first['references'][0]['version_id']
        path = f'/versions/{vid}/chunks/1'
        assert client.get(LIB + '/' + c + path).status_code == 404
        assert client.get('/api/projects/' + p['id'] + '/data' + path).status_code == 404
        new = '耳机新版提供风声。'
        ingest(client, LIB + '/' + a, new)
        assert client.get(LIB + '/' + a + path).json()['quote'] == first['references'][0]['quote']
        direction = p['state']['directions'][0]['id']
        p = submit(client, p, 'choose', direction_id=direction).json()
        assert writer.calls == ['extract', 'brainstorm', 'compose', 'review']
        assert p['state']['draft'] == STORY + new
        assert p['state']['original_story'] == '耳机广告'
        assert p['state']['writer_history'][0] == first
        for _, payload in writer.payloads[-2:]:
            assert payload['project_evidence'][0]['version'] == 2
            assert payload['writer_preferences']['checks'] == '核对颜色'
            assert '绝密' not in str(payload)
        confirmed = submit(client, p, 'confirm').json()
        assert confirmed['state']['status'] == 'confirmed'
        assert len(confirmed['state']['writer_history']) == 2


def test_private_project_opt_in_clear_and_invalid_scope(database_url):
    writer = CreativeModel()
    with session(database_url, writer) as client:
        for knowledge in (dict(include_project=True), dict(library_ids=[str(uuid4())]*2)):
            assert client.post('/api/projects', json=dict(story=STORY, knowledge=knowledge)).status_code == 422
        assert client.post('/api/projects', json=dict(story=STORY, mode='direct', knowledge={})).status_code == 422
        a = client.post('/api/projects', json=dict(story=STORY, mode='direct')).json()
        ingest(client, '/api/projects/' + a['id'] + '/data', '耳机其他项目内容')
        wrong = dict(library_ids=[a['id']])
        assert client.post('/api/projects', json=dict(story=STORY, knowledge=wrong)).status_code == 409
        assert not writer.calls
        p = client.post('/api/projects', json=dict(story=STORY)).json()
        assert 'project_evidence' not in writer.payloads[-1][1]
        ingest(client, '/api/projects/' + p['id'] + '/data', '耳机本项目内容')
        assert submit(client, p, 'revise', feedback='耳机', knowledge=wrong).status_code == 409
        assert len(writer.calls) == 2
        p = submit(client, p, 'revise', feedback='耳机', knowledge=dict(include_project=True)).json()
        refs = p['state']['writer_history'][-1]['references']
        assert [r['quote'] for r in refs] == ['耳机本项目内容']
        p = submit(client, p, 'clarify', feedback='耳机保留', knowledge={}).json()
        assert p['state']['writer_knowledge'] is None
        assert 'project_evidence' not in writer.payloads[-1][1]
        assert len(p['state']['writer_history']) == 1


def test_hybrid_retry_reuses_evidence_and_empty_library_is_visible(database_url, monkeypatch):
    queries = []
    def record(self, query):
        queries.append(query)
        return self.encode(query)
    monkeypatch.setattr(CharacterEmbedding, 'encode_query', record)
    writer = CreativeModel()
    writer.fail = True
    with session(database_url, writer) as client:
        a = library(client, '风格', '耳机广告')
        b = library(client, '空库')
        selection = dict(library_ids=[a, b], mode='hybrid', priority='耳机')
        p = client.post('/api/projects', json=dict(story='耳机广告', mode='free', knowledge=selection)).json()
        assert p['state']['status'] == 'failed', p
        captured = p['state']['writer_history'][0]
        assert captured['sources'][1]['candidates'] == 0
        assert captured['references'][0]['quote'] == '耳机广告'
        ingest(client, LIB + '/' + a, '耳机广告新版')
        writer.fail = False
        p = client.post('/api/projects/' + p['id'] + '/retry').json()
        assert p['state']['writer_history'] == [captured]
        assert writer.calls == ['plan', 'plan', 'compose', 'review']
        assert queries == [captured['query']]
        for _, payload in writer.payloads:
            assert payload['project_evidence'] == captured['references']


def test_priority_changes_ranking_and_preferences_are_not_evidence(database_url):
    writer = CreativeModel()
    with session(database_url, writer) as client:
        key = library(client, '场记', 'alpha bravo charlie')
        path = LIB + '/' + key
        assert client.post(path + '/sources', json=dict(title='补充', body='cobalt')).is_success
        query = dict(mode='bm25', query='cobalt alpha bravo charlie')
        assert client.post(path + '/search', json=query).json()[0]['title'] == '产品手册'
        for terms, expected in [
            (dict(library_ids=[key], priority='cobalt'), ['补充', '产品手册']),
            (dict(library_ids=[key], style='cobalt', checks='alpha'), []),
            (dict(style='cobalt'), []),
        ]:
            story = 'alpha bravo charlie' if terms.get('priority') else 'unrelated'
            p = client.post('/api/projects', json=dict(story=story, knowledge=terms)).json()
            snapshot = p['state']['writer_history'][0]
            assert [r['title'] for r in snapshot['references']] == expected
            assert writer.payloads[-1][1]['project_evidence'] == snapshot['references']
            if not expected:
                assert all(not s['candidates'] for s in snapshot['sources'])


def test_library_owner_constraint_and_downgrade_guard(database_url):
    with session(database_url, CreativeModel()) as client:
        library(client, '道具', '记录')
        engine = client.app.state.stories.repo.engine
        for assignment in ("project_id='other'", "library_id=NULL"):
            with pytest.raises(IntegrityError), engine.begin() as conn:
                conn.execute(text('UPDATE fp_data_versions SET ' + assignment))
        cfg = Config(str(ROOT / 'alembic.ini'))
        cfg.attributes['database_url'] = database_url
        with pytest.raises(RuntimeError, match='拒绝丢弃'):
            command.downgrade(cfg, '0017_data_pins')
        assert client.get(LIB).json()[0]['documents'] == 1


def test_four_libraries_allowed_and_five_rejected(database_url):
    writer = CreativeModel()
    with session(database_url, writer) as client:
        keys = [library(client, '四库-' + str(i), 'witness token unique' + str(i))
                for i in range(5)]
        five = client.post('/api/projects', json=dict(
            story='witness token', knowledge=dict(library_ids=keys)))
        assert five.status_code == 422
        response = client.post('/api/projects', json=dict(
            story='witness token', knowledge=dict(library_ids=keys[:4])))
        assert response.status_code == 201, response.text
        project = response.json()
        references = project['state']['writer_history'][0]['references']
        assert [row['library_id'] for row in references] == keys[:4]
        assert len(references) <= 5
        assert sum(len(row['quote']) for row in references) <= 3000


def test_houguang_brief_delivers_four_libraries_to_writer(database_url):
    class RecordingWriter(CreativeModel):
        def generate(self, task, payload, schema):
            result, usage = super().generate(task, payload, schema)
            if task == 'brainstorm':
                result['directions'][0] = {
                    'title': '守到天明',
                    'outline': '提灯旅人穿越雪原，在冰湖边守过冬至长夜，望见远山日出。',
                }
            return result, usage

    brief = (
        '《候光》是一条可在自媒体平台发布的冬至短片。从北半球一年中最长的夜晚守到日出，'
        '用冬至第三候“水泉动”、传统说法“冬至一阳生”和“白昼自此渐长”表达黑夜过后的变化。'
        '雪原、远山、冰湖提供空间尺度，提灯旅人是情绪主体。'
        '先让观众认出行走中的那盏灯，再让旅人在湖边停下，最后用日出回应等待。'
    )
    constraints = (
        '35–45 秒，9:16 竖屏。无真人出镜，AI 画面加克制的旁白或字幕。'
        '用背影、侧影和局部动作，不依赖正脸或口型。冷蓝灰为底，日出只给一点暖金，'
        '采用慢推、慢移或固定机位，留出雪地、天空和声音的空间。'
        '不做纯风景拼贴、九九消寒图的案头路线或冬至饮食科普。'
    )
    writer = RecordingWriter(idea=True)
    with session(database_url, writer) as client:
        libraries = load_importer().load_kit(KIT)
        ids = {lib['name']: library(client, lib['name']) for lib in libraries}
        for lib in libraries:
            for doc in lib['docs']:
                source = {field: doc[field] for field in ('title', 'body')}
                result = client.post(f"{LIB}/{ids[lib['name']]}/sources", json=source)
                assert result.is_success, (doc['path'], result.text)
        preset = next(preset for preset in client.get('/api/knowledge/presets').json()['presets']
                      if preset['id'] == 'new-chinese-winter-film')
        selection = {field: preset[field] for field in ('mode', 'priority', 'style', 'checks')}
        selection.update(library_ids=[ids[name] for name in preset['library_names']], preset_id=preset['id'])

        result = client.post('/api/projects', json=dict(
            story=brief, constraints=constraints, mode='collaborative', knowledge=selection))
        assert result.status_code == 201, result.text
        project = result.json()
        result = submit(client, project, 'choose', direction_id=project['state']['directions'][0]['id'])
        assert result.is_success, result.text
        history = result.json()['state']['writer_history']
        assert writer.calls == ['extract', 'brainstorm', 'compose', 'review']
        assert 'project_evidence' not in writer.payloads[0][1]

        for (_, payload), saved in zip(writer.payloads[1:], (history[0], history[1], history[1]), strict=True):
            evidence = payload['project_evidence']
            assert evidence == saved['references']
            assert {ref['library_id'] for ref in evidence} == set(ids.values())
            assert len(evidence) <= 5
            assert sum(len(ref['quote']) for ref in evidence) <= 3000
            seasonal = '\n'.join(ref['quote'] for ref in evidence
                                 if ref['library_id'] == ids[libraries[0]['name']])
            for claim, attribution in [
                ('水泉动是冬至第三候', '《月令七十二候集解·冬至》'),
                ('冬至一阳生是传统阴阳观念', '《周易》'),
                ('白昼渐长是北半球冬至之后的天文趋势', '中国气象局'),
            ]:
                assert claim in seasonal and attribution in seasonal, (claim, seasonal)
            for ref in evidence:
                citation = client.get(
                    f"{LIB}/{ref['library_id']}/versions/{ref['version_id']}/chunks/{ref['ordinal']}")
                assert citation.is_success, citation.text
                assert citation.json()['body'][ref['begin_at']:ref['end_at']] == ref['quote']
