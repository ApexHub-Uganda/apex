import { createContext, useContext, useState, useEffect, useCallback, useMemo } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { authService } from '../services/authService';
import { getStoredTokens } from '../services/api';
import { isSchoolAdminRole, isSchoolPortalRole, normalizeRole } from '../config/schoolRoles';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const queryClient = useQueryClient();
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [isAuthenticated, setIsAuthenticated] = useState(false);

  const clearSession = useCallback(() => {
    queryClient.clear();
    setUser(null);
    setIsAuthenticated(false);
    localStorage.removeItem('apex_user_email');
    localStorage.removeItem('apex_tenant_id');
    queryClient.removeQueries({ queryKey: ['tenant', 'context'] });
    queryClient.removeQueries({ queryKey: ['school-admin-dashboard'] });
    queryClient.removeQueries({ queryKey: ['tenant', 'role-permissions'] });
  }, [queryClient]);

  const loadUser = useCallback(async () => {
    const { access } = getStoredTokens();
    if (!access) {
      setLoading(false);
      return;
    }

    try {
      const profile = await authService.getProfile();
      setUser(profile);
      setIsAuthenticated(true);
      localStorage.setItem('apex_user_email', profile.email);
      const tenantId = profile.tenant || profile.tenant_id;
      if (tenantId) {
        localStorage.setItem('apex_tenant_id', tenantId);
      }
    } catch {
      clearSession();
    } finally {
      setLoading(false);
    }
  }, [clearSession]);

  useEffect(() => {
    loadUser();
  }, [loadUser]);

  useEffect(() => {
    const handleAuthExpired = () => clearSession();
    window.addEventListener('apex:auth-expired', handleAuthExpired);
    return () => window.removeEventListener('apex:auth-expired', handleAuthExpired);
  }, [clearSession]);

  useEffect(() => {
    const handleAccountChange = (event) => {
      if (event.key && event.key !== 'apex_access_token') return;
      queryClient.clear();
      if (getStoredTokens().access) {
        setLoading(true);
        loadUser();
      } else {
        setUser(null);
        setIsAuthenticated(false);
        setLoading(false);
      }
    };
    window.addEventListener('storage', handleAccountChange);
    return () => window.removeEventListener('storage', handleAccountChange);
  }, [loadUser, queryClient]);

  const login = async (credentials) => {
    const data = await authService.login(credentials);
    queryClient.clear();
    setUser(data.user);
    setIsAuthenticated(true);
    localStorage.setItem('apex_user_email', data.user.email);
    await queryClient.invalidateQueries({ queryKey: ['tenant'] });
    await queryClient.invalidateQueries({ queryKey: ['school-admin-dashboard'] });
    return data;
  };

  const loginWithGoogle = async (credential, remember = true) => {
    const data = await authService.loginWithGoogle(credential, remember);
    queryClient.clear();
    setUser(data.user);
    setIsAuthenticated(true);
    localStorage.setItem('apex_user_email', data.user.email);
    await queryClient.invalidateQueries({ queryKey: ['tenant'] });
    await queryClient.invalidateQueries({ queryKey: ['school-admin-dashboard'] });
    return data;
  };

  const logout = async () => {
    await authService.logout();
    clearSession();
  };

  const updateUser = (updates) => {
    setUser((prev) => (prev ? { ...prev, ...updates } : null));
  };

  /** Switch dual-role active portal (reloads tokens + tenant context). */
  const switchRole = async (role) => {
    const payload = await authService.switchRole(role);
    queryClient.clear();
    if (payload?.user) {
      setUser(payload.user);
      setIsAuthenticated(true);
    }
    await queryClient.invalidateQueries({ queryKey: ['tenant'] });
    await queryClient.invalidateQueries({ queryKey: ['school-admin-dashboard'] });
    await queryClient.invalidateQueries({ queryKey: ['profile'] });
    // Hard navigation so layouts/menus remount for the new role
    const nextRole = normalizeRole(payload?.user?.effective_role || payload?.user?.role || role);
    if (nextRole === 'parent') {
      window.location.assign('/school-admin');
    } else if (nextRole === 'super_admin') {
      window.location.assign('/super-admin');
    } else {
      window.location.assign('/school-admin');
    }
    return payload;
  };

  const effectiveRole = useMemo(
    () => normalizeRole(user?.active_role || user?.effective_role || user?.role),
    [user?.active_role, user?.effective_role, user?.role],
  );

  const availableRoles = useMemo(
    () => user?.available_roles || (user?.role ? [normalizeRole(user.role)] : []),
    [user?.available_roles, user?.role],
  );

  const canSwitchRole = Boolean(
    user?.can_switch_role
    || (availableRoles && availableRoles.length > 1),
  );

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        isAuthenticated,
        login,
        loginWithGoogle,
        logout,
        switchRole,
        updateUser,
        effectiveRole,
        availableRoles,
        canSwitchRole,
        isSuperAdmin: effectiveRole === 'super_admin',
        // Authorization shortcuts must follow the active role only. Profile
        // flags may describe a previous role until the next profile refresh.
        isSchoolAdmin: effectiveRole === 'super_admin' || isSchoolAdminRole(effectiveRole),
        isSchoolPortalUser: effectiveRole === 'super_admin' || isSchoolPortalRole(effectiveRole),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuthContext() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuthContext must be used within AuthProvider');
  return ctx;
}

export default AuthContext;
