
import { Outlet } from "react-router-dom";
import Navbar from "./Navbar";

function ProtectedLayout() {
    return (
        <div className="min-h-screen bg-slate-950">
            <Navbar />

            <Outlet />
        </div>
    );
}

export default ProtectedLayout;
