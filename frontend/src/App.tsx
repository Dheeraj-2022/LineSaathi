import type { ReactNode } from "react";
import { BrowserRouter, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { Layout } from "./components/Layout";
import { Loading } from "./components/ui";
import { AuthProvider, useAuth } from "./lib/auth";
import { Analytics } from "./pages/Analytics";
import { ApprovalDetail, Approvals } from "./pages/Approvals";
import { AssetDetail, Assets } from "./pages/Assets";
import { Audit } from "./pages/Audit";
import { Dashboard } from "./pages/Dashboard";
import { Documents } from "./pages/Documents";
import { Handovers } from "./pages/Handovers";
import { Inventory } from "./pages/Inventory";
import { Login, Register } from "./pages/Login";
import { Onboarding } from "./pages/Onboarding";
import { PurchaseRequests } from "./pages/PurchaseRequests";
import { Settings } from "./pages/Settings";
import { Users } from "./pages/Users";
import { Voice } from "./pages/Voice";
import { WorkOrderDetail, WorkOrders } from "./pages/WorkOrders";

function Protected({ children, perm }: { children: ReactNode; perm?: string }) {
  const { user, loading, can } = useAuth();
  const loc = useLocation();
  if (loading) return <Loading />;
  if (!user) return <Navigate to="/login" state={{ from: loc.pathname }} replace />;
  if (user.role === "plant_admin" && !user.onboarding_complete && loc.pathname !== "/onboarding") return <Navigate to="/onboarding" replace />;
  if (perm && !can(perm)) {
    return <div className="p-10 text-center text-sm text-slate-500">Your role does not have access to this page.</div>;
  }
  return <>{children}</>;
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/onboarding" element={<Protected perm="admin.manage"><Onboarding /></Protected>} />
          <Route element={<Protected><Layout /></Protected>}>
            <Route index element={<Dashboard />} />
            <Route path="voice" element={<Protected perm="voice.use"><Voice /></Protected>} />
            <Route path="work-orders" element={<Protected perm="workorder.read"><WorkOrders /></Protected>} />
            <Route path="work-orders/:id" element={<Protected perm="workorder.read"><WorkOrderDetail /></Protected>} />
            <Route path="approvals" element={<Protected perm="approval.read"><Approvals /></Protected>} />
            <Route path="approvals/:id" element={<Protected perm="approval.read"><ApprovalDetail /></Protected>} />
            <Route path="assets" element={<Protected perm="asset.read"><Assets /></Protected>} />
            <Route path="assets/:id" element={<Protected perm="asset.read"><AssetDetail /></Protected>} />
            <Route path="documents" element={<Protected perm="asset.read"><Documents /></Protected>} />
            <Route path="inventory" element={<Protected perm="inventory.read"><Inventory /></Protected>} />
            <Route path="purchase-requests" element={<Protected perm="purchase.read"><PurchaseRequests /></Protected>} />
            <Route path="analytics" element={<Protected perm="analytics.read"><Analytics /></Protected>} />
            <Route path="handovers" element={<Protected perm="handover.read"><Handovers /></Protected>} />
            <Route path="audit" element={<Protected perm="audit.read"><Audit /></Protected>} />
            <Route path="users" element={<Protected perm="admin.manage"><Users /></Protected>} />
            <Route path="settings" element={<Protected perm="admin.manage"><Settings /></Protected>} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
