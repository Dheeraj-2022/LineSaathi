import { Lock } from "lucide-react";
import { lazy, Suspense, type ComponentType, type ReactNode } from "react";
import { BrowserRouter, Link, Navigate, Route, Routes, useLocation } from "react-router-dom";
import { LogoMark } from "./components/brand";
import { Layout } from "./components/Layout";
import { ToastProvider } from "./components/toast";
import { Button, Loading, PageSkeleton } from "./components/ui";
import { AuthProvider, useAuth } from "./lib/auth";
import { Dashboard } from "./pages/Dashboard";
import { Login, Register } from "./pages/Login";

/** Route-level code splitting: a technician's tablet loads the voice screen without the admin pages. */
function page<K extends string>(load: () => Promise<Record<K, ComponentType>>, name: K) {
  return lazy(() => load().then((m) => ({ default: m[name] })));
}
const Voice = page(() => import("./pages/Voice"), "Voice");
const WorkOrders = page(() => import("./pages/WorkOrders"), "WorkOrders");
const WorkOrderDetail = page(() => import("./pages/WorkOrders"), "WorkOrderDetail");
const Approvals = page(() => import("./pages/Approvals"), "Approvals");
const ApprovalDetail = page(() => import("./pages/Approvals"), "ApprovalDetail");
const Assets = page(() => import("./pages/Assets"), "Assets");
const AssetDetail = page(() => import("./pages/Assets"), "AssetDetail");
const Documents = page(() => import("./pages/Documents"), "Documents");
const Inventory = page(() => import("./pages/Inventory"), "Inventory");
const PurchaseRequests = page(() => import("./pages/PurchaseRequests"), "PurchaseRequests");
const Analytics = page(() => import("./pages/Analytics"), "Analytics");
const Handovers = page(() => import("./pages/Handovers"), "Handovers");
const Audit = page(() => import("./pages/Audit"), "Audit");
const Users = page(() => import("./pages/Users"), "Users");
const Settings = page(() => import("./pages/Settings"), "Settings");
const Onboarding = page(() => import("./pages/Onboarding"), "Onboarding");

function Splash() {
  return (
    <div className="flex h-full items-center justify-center bg-navy-900" role="status" aria-label="Loading LineSaathi">
      <div className="relative">
        <span className="absolute inset-0 rounded-2xl bg-brand-500/30 animate-pulse-ring" aria-hidden />
        <LogoMark className="relative size-12" />
      </div>
    </div>
  );
}

function NoAccess() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center p-10 text-center">
      <span className="mb-4 flex size-12 items-center justify-center rounded-xl bg-slate-100 text-slate-500"><Lock className="size-5" /></span>
      <p className="text-base font-semibold text-slate-900">Your role does not have access to this page</p>
      <p className="mt-1 max-w-sm text-sm text-slate-500">Access follows the role your plant administrator assigned. Ask them if you need it.</p>
      <Link to="/" className="mt-5"><Button>Back to overview</Button></Link>
    </div>
  );
}

function Protected({ children, perm }: { children: ReactNode; perm?: string }) {
  const { user, loading, can } = useAuth();
  const loc = useLocation();
  if (loading) return <Splash />;
  if (!user) return <Navigate to="/login" state={{ from: loc.pathname }} replace />;
  if (user.role === "plant_admin" && !user.onboarding_complete && loc.pathname !== "/onboarding") return <Navigate to="/onboarding" replace />;
  if (perm && !can(perm)) return <NoAccess />;
  return <Suspense fallback={loc.pathname === "/voice" ? <Loading dark label="Starting the voice agent…" /> : <PageSkeleton />}>{children}</Suspense>;
}

export function App() {
  return (
    <AuthProvider>
      <ToastProvider>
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
      </ToastProvider>
    </AuthProvider>
  );
}
