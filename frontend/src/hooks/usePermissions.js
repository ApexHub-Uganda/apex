import { useMemo, useCallback } from 'react';
import { useAuth } from './useAuth';
import { useTenantContext } from '../context/TenantContext';

export function usePermissions() {
  const { user, isSchoolAdmin } = useAuth();
  const {
    permissions,
    modulePermissions,
    featurePermissions,
    canAccessModule,
    canAccessFeature,
  } = useTenantContext();

  const permissionList = useMemo(
    // An empty list from the active tenant context is authoritative. Falling
    // back based on length can reuse the previous role's privileges after a
    // dual-role switch.
    () => (Array.isArray(permissions)
      ? permissions
      : (Array.isArray(user?.permissions) ? user.permissions : [])),
    [permissions, user?.permissions],
  );

  const hasPermission = useCallback((permission) => {
    if (isSchoolAdmin) return true;
    if (!permissionList.length) return false;
    if (permissionList.includes('*')) return true;
    if (permissionList.includes(permission)) return true;

    const [namespace] = permission.split('.');
    if (permissionList.includes(`${namespace}.*`)) return true;
    if (permissionList.includes('school.*') && permission.startsWith('school.')) return true;

    return false;
  }, [permissionList, isSchoolAdmin]);

  const canReadModule = useCallback(
    (moduleKey) => canAccessModule(moduleKey, false),
    [canAccessModule],
  );

  const canWriteModule = useCallback(
    (moduleKey) => canAccessModule(moduleKey, true),
    [canAccessModule],
  );

  const canReadFeature = useCallback(
    (featureKey) => canAccessFeature(featureKey, false),
    [canAccessFeature],
  );

  const canWriteFeaturePerm = useCallback(
    (featureKey) => canAccessFeature(featureKey, true),
    [canAccessFeature],
  );

  const hasAnyPermission = (...perms) => perms.some(hasPermission);
  const hasAllPermissions = (...perms) => perms.every(hasPermission);

  return {
    user,
    isSchoolAdmin: Boolean(isSchoolAdmin),
    permissions: permissionList,
    modulePermissions,
    featurePermissions,
    canReadFeature,
    canWriteFeature: canWriteFeaturePerm,
    hasPermission,
    hasAnyPermission,
    hasAllPermissions,
    canReadModule,
    canWriteModule,
    canManage: hasPermission('manage') || isSchoolAdmin,
    canView: hasPermission('view') || isSchoolAdmin,
    canCreate: (moduleOrFeatureKey) => (
      canAccessFeature(moduleOrFeatureKey, true) || canWriteModule(moduleOrFeatureKey)
    ),
    canEdit: (moduleOrFeatureKey) => (
      canAccessFeature(moduleOrFeatureKey, true) || canWriteModule(moduleOrFeatureKey)
    ),
    canDelete: (moduleOrFeatureKey) => (
      canAccessFeature(moduleOrFeatureKey, true) || canWriteModule(moduleOrFeatureKey)
    ),
    // Delete is a directory write capability (not a sellable plan feature).
    canReadDeleteUser: (directoryFeatureKey) => (
      isSchoolAdmin
      || (directoryFeatureKey
        ? canAccessFeature(directoryFeatureKey, false)
        : canAccessFeature('student_management', false)
          || canAccessFeature('parent_management', false)
          || canAccessFeature('staff_management', false))
    ),
    canWriteDeleteUser: (directoryFeatureKey) => (
      isSchoolAdmin
      || (directoryFeatureKey
        ? canAccessFeature(directoryFeatureKey, true)
        : false)
    ),
  };
}

export default usePermissions;
