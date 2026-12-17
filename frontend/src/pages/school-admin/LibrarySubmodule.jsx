import EntityListPage from '../../components/EntityListPage';
import { getEntityConfig } from '../../config/entityRegistry';

const TITLES = {
  library_copy_inventory: 'Library Copy Inventory',
  library_locations: 'Library Locations',
  library_acquisitions: 'Library Acquisitions',
  library_policy: 'Circulation Policy',
};

export function LibrarySubmodule({ configKey }) {
  const config = getEntityConfig(configKey);
  if (!config) return null;
  return (
    <EntityListPage
      title={TITLES[configKey] || 'Library'}
      featureKey="library_management"
      config={config}
    />
  );
}

export default LibrarySubmodule;
