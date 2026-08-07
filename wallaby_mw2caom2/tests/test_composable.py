# ***********************************************************************
# ******************  CANADIAN ASTRONOMY DATA CENTRE  *******************
# *************  CENTRE CANADIEN DE DONNÉES ASTRONOMIQUES  **************
#
#  (c) 2026.                            (c) 2026.
#  Government of Canada                 Gouvernement du Canada
#  National Research Council            Conseil national de recherches
#  Ottawa, Canada, K1A 0R6              Ottawa, Canada, K1A 0R6
#  All rights reserved                  Tous droits réservés
#
#  NRC disclaims any warranties,        Le CNRC dénie toute garantie
#  expressed, implied, or               énoncée, implicite ou légale,
#  statutory, of any kind with          de quelque nature que ce
#  respect to the software,             soit, concernant le logiciel,
#  including without limitation         y compris sans restriction
#  any warranty of merchantability      toute garantie de valeur
#  or fitness for a particular          marchande ou de pertinence
#  purpose. NRC shall not be            pour un usage particulier.
#  liable in any event for any          Le CNRC ne pourra en aucun cas
#  damages, whether direct or           être tenu responsable de tout
#  indirect, special or general,        dommage, direct ou indirect,
#  consequential or incidental,         particulier ou général,
#  arising from the use of the          accessoire ou fortuit, résultant
#  software.  Neither the name          de l'utilisation du logiciel. Ni
#  of the National Research             le nom du Conseil National de
#  Council of Canada nor the            Recherches du Canada ni les noms
#  names of its contributors may        de ses  participants ne peuvent
#  be used to endorse or promote        être utilisés pour approuver ou
#  products derived from this           promouvoir les produits dérivés
#  software without specific prior      de ce logiciel sans autorisation
#  written permission.                  préalable et particulière
#                                       par écrit.
#
#  This file is part of the             Ce fichier fait partie du projet
#  OpenCADC project.                    OpenCADC.
#
#  OpenCADC is free software:           OpenCADC est un logiciel libre ;
#  you can redistribute it and/or       vous pouvez le redistribuer ou le
#  modify it under the terms of         modifier suivant les termes de
#  the GNU Affero General Public        la “GNU Affero General Public
#  License as published by the          License” telle que publiée
#  Free Software Foundation,            par la Free Software Foundation
#  either version 3 of the              : soit la version 3 de cette
#  License, or (at your option)         licence, soit (à votre gré)
#  any later version.                   toute version ultérieure.
#
#  OpenCADC is distributed in the       OpenCADC est distribué
#  hope that it will be useful,         dans l’espoir qu’il vous
#  but WITHOUT ANY WARRANTY;            sera utile, mais SANS AUCUNE
#  without even the implied             GARANTIE : sans même la garantie
#  warranty of MERCHANTABILITY          implicite de COMMERCIALISABILITÉ
#  or FITNESS FOR A PARTICULAR          ni d’ADÉQUATION À UN OBJECTIF
#  PURPOSE.  See the GNU Affero         PARTICULIER. Consultez la Licence
#  General Public License for           Générale Publique GNU Affero
#  more details.                        pour plus de détails.
#
#  You should have received             Vous devriez avoir reçu une
#  a copy of the GNU Affero             copie de la Licence Générale
#  General Public License along         Publique GNU Affero avec
#  with OpenCADC.  If not, see          OpenCADC ; si ce n’est
#  <http://www.gnu.org/licenses/>.      pas le cas, consultez :
#                                       <http://www.gnu.org/licenses/>.
#
#  $Revision: 4 $
#
# ***********************************************************************
#

from collections import deque
from datetime import datetime, timedelta

from mock import patch, PropertyMock

from caom2pipe.data_source_composable import RunnerMeta
from caom2pipe.manage_composable import Config, State, StorageName, TaskType
from wallaby_mw2caom2.main_app import Wallaby_MWName
from wallaby_mw2caom2 import composable


@patch('caom2pipe.client_composable.ClientCollection')
@patch('caom2pipe.execute_composable.OrganizeExecutesRunnerMeta.do_one')
def test_run(do_one_mock, clients_mock, test_config, tmp_path, change_test_dir):
    do_one_mock.return_value = (0, None)
    test_f_id = 'test_file_id'
    test_f_name = f'{test_f_id}.fits'
    test_config.change_working_directory(tmp_path.as_posix())
    test_config.proxy_file_name = 'test_proxy.fqn'
    test_config.task_types = [TaskType.INGEST]
    test_config.write_to_file(test_config)

    with open(test_config.proxy_fqn, 'w') as f:
        f.write('test content')
    with open(test_config.work_fqn, 'w') as f:
        f.write(test_f_name)

    try:
        # execution
        test_result = composable._run()
    except Exception as e:
        assert False, e

    assert test_result == 0, 'wrong return value'
    assert do_one_mock.called, 'should have been called'
    args, kwargs = do_one_mock.call_args
    test_storage = args[0]
    assert isinstance(test_storage, StorageName), type(test_storage)
    assert test_storage.file_name == test_f_name, 'wrong file name'
    assert test_storage.source_names[0] == test_f_name, 'wrong fname on disk'


@patch('caom2pipe.data_source_composable.QueryTimeBoxDataSourceRunnerMeta._initialize_end_dt')
@patch(
    'caom2pipe.data_source_composable.QueryTimeBoxDataSourceRunnerMeta.end_dt',
    new_callable=PropertyMock(return_value=datetime(year=2019, month=3, day=7, hour=19, minute=5))
)
@patch('caom2pipe.client_composable.ClientCollection')
@patch(
    'caom2pipe.data_source_composable.QueryTimeBoxDataSourceRunnerMeta.get_time_box_work', autospec=True,
)
@patch('caom2pipe.execute_composable.OrganizeExecutesRunnerMeta.do_one')
def test_run_incremental(
        run_mock,
    get_work_mock,
    clients_mock,
    end_time_mock,
    initialize_end_dt_mock,
    test_data_dir,
    test_config,
    tmp_path,
    change_test_dir,
):
    test_obs_id = 'test_obs_id'
    test_f_name = f'{test_obs_id}.fits'
    test_config.logging_level = 'DEBUG'
    test_config.change_working_directory(tmp_path)
    test_config.proxy_file_name = 'cadcproxy.pem'
    test_config.write_to_file(test_config)
    with open(test_config.proxy_fqn, 'w') as f:
        f.write('test content')

    test_state_fqn = f'{tmp_path}/state.yml'
    start_time = datetime(year=2019, month=3, day=3, hour=19, minute=5)
    State.write_bookmark(test_state_fqn, test_config.bookmark, start_time)
    Config.write_to_file(test_config)
    run_mock.return_value = (0, None)

    def _mock_query_listing(_, ignore_prev_exec_dt, ignore_exec_dt):
        TEST_TIME = datetime(year=2019, month=3, day=7, hour=19, minute=5)
        result = deque()
        dt = TEST_TIME - timedelta(minutes=5)
        storage_name = Wallaby_MWName(source_names=[f'{test_data_dir}/{test_f_name}'])
        result.append(RunnerMeta(storage_name, dt))
        return result

    get_work_mock.side_effect = _mock_query_listing

    # execution
    test_result = composable._run_incremental()
    assert test_result == 0, 'mocking correct execution'
    assert run_mock.called, 'should have been called'
    args, _ = run_mock.call_args
    test_storage = args[0]
    assert isinstance(test_storage, Wallaby_MWName), type(test_storage)
    assert test_storage.obs_id == test_obs_id, f'wrong obs id {test_storage.obs_id}'
    assert test_storage.file_name == test_f_name, 'wrong file name'
    assert not clients_mock.data_client.get.called, 'data get'
    assert not clients_mock.data_client.get_head.called, 'data get_head'
    assert not clients_mock.data_client.info.called, 'data info'
    assert not clients_mock.data_client.put.called, 'data put'
    assert not clients_mock.data_client.remove.called, 'data remove'
    assert not clients_mock.metadata_client.create.called, 'metadata create'
    assert not clients_mock.metadata_client.read.called, 'metadata read'
    assert not clients_mock.metadata_client.update.called, 'metadata update'
    assert not clients_mock.metadata_client.delete.called, 'metadata delete'
