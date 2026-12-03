(function () {
  var nav = document.getElementById("siteNav");
  var toggle = document.getElementById("navToggle");
  if (!nav) return;

  var links = Array.prototype.slice.call(nav.querySelectorAll("a[data-nav]"));

  function pathName() {
    return location.pathname.replace(/\/+$/, "") || "/";
  }

  function currentKey() {
    var path = pathName();
    if (path === "/contacto") return "contacto";
    if (path === "/sobre-nosotros") return "nosotros";
    if (path === "/" && location.hash === "#productos") return "perfumes";
    if (path === "/") return "inicio";
    return "";
  }

  function mark() {
    var key = currentKey();
    links.forEach(function (a) {
      var on = a.getAttribute("data-nav") === key;
      a.classList.toggle("active", on);
      if (on) a.setAttribute("aria-current", key === "perfumes" ? "true" : "page");
      else a.removeAttribute("aria-current");
    });
  }

  function setOpen(open) {
    if (!toggle) return;
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
    toggle.setAttribute("aria-label", open ? "Cerrar menú" : "Abrir menú");
    nav.classList.toggle("is-open", open);
    document.body.classList.toggle("nav-open", open);
  }

  if (toggle) {
    toggle.addEventListener("click", function () {
      setOpen(toggle.getAttribute("aria-expanded") !== "true");
    });
  }

  document.addEventListener("click", function (e) {
    if (!nav.classList.contains("is-open")) return;
    if (nav.contains(e.target) || (toggle && toggle.contains(e.target))) return;
    setOpen(false);
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") setOpen(false);
  });

  links.forEach(function (a) {
    a.addEventListener("click", function (e) {
      var key = a.getAttribute("data-nav");
      var onHome = pathName() === "/";
      if (onHome && key === "perfumes") {
        var target = document.getElementById("productos");
        if (target) {
          e.preventDefault();
          history.pushState(null, "", "/#productos");
          target.scrollIntoView({ behavior: "smooth", block: "start" });
          setOpen(false);
          mark();
          return;
        }
      }
      if (onHome && key === "inicio") {
        e.preventDefault();
        history.pushState(null, "", "/");
        window.scrollTo({ top: 0, behavior: "smooth" });
        setOpen(false);
        mark();
        return;
      }
      setOpen(false);
    });
  });

  window.addEventListener("hashchange", mark);
  mark();
})();
