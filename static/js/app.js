// Interacciones del lado del cliente (no sustituyen la validación del servidor)
document.addEventListener("DOMContentLoaded", () => {

    // 1) Registro: el botón se activa solo al aceptar términos
    const checkbox = document.getElementById("rTYC");
    const btnsubmit = document.getElementById("rsubmit");
    if (checkbox && btnsubmit) {
        checkbox.addEventListener("change", function () {
            btnsubmit.disabled = !this.checked;
        });
    }

    // 2) Confirmar eliminaciones con la ventana modal de Bootstrap
    const modalEl = document.getElementById("modalConfirmar");
    if (modalEl) {
        const modal = new bootstrap.Modal(modalEl);
        let formularioPendiente = null;
        document.querySelectorAll("form[data-confirmar]").forEach((form) => {
            form.addEventListener("submit", (e) => {
                e.preventDefault();
                formularioPendiente = form;
                document.getElementById("modalTexto").textContent = form.dataset.confirmar;
                modal.show();
            });
        });
        document.getElementById("modalAceptar").addEventListener("click", () => {
            if (formularioPendiente) formularioPendiente.submit();
        });
    }

    // 3) Filtro rápido en las tablas del panel de administración
    document.querySelectorAll(".ow-buscador").forEach((input) => {
        const tabla = document.getElementById(input.dataset.tabla);
        input.addEventListener("input", () => {
            const texto = input.value.toLowerCase();
            tabla.querySelectorAll("tbody tr").forEach((fila) => {
                fila.style.display = fila.textContent.toLowerCase().includes(texto) ? "" : "none";
            });
        });
    });

    // 4) Las alertas de éxito se cierran solas después de 5 segundos
    document.querySelectorAll(".alert-success").forEach((alerta) => {
        setTimeout(() => bootstrap.Alert.getOrCreateInstance(alerta).close(), 5000);
    });
});
