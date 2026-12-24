(() => {
  const root = document.documentElement;
  const still = location.hash.includes("still");
  if (still) {
    root.style.setProperty("--vh", "9px");
    document.fonts.ready.then(() => (root.dataset.height = root.scrollHeight));
  }
  if (location.hash === "#fit") document.fonts.ready.then(() => (root.dataset.over = root.scrollWidth - innerWidth));

  const moving = document.querySelectorAll(".move, .cover .digits");
  if (!still && "IntersectionObserver" in window && matchMedia("(prefers-reduced-motion: no-preference)").matches) {
    document.querySelectorAll(".cover .digits .d").forEach((d, i) => d.style.setProperty("--n", i));
    const seen = new IntersectionObserver(
      (entries) =>
        entries.forEach((e) => {
          if (!e.isIntersecting) return;
          e.target.classList.remove("pre");
          seen.unobserve(e.target);
        }),
      { threshold: 0.2 },
    );
    moving.forEach((svg) => {
      svg.classList.add("pre");
      seen.observe(svg);
    });
    addEventListener("beforeprint", () => moving.forEach((svg) => svg.classList.remove("pre")));
  }

  const store = document.getElementById("who");
  if (store) {
    const who = JSON.parse(store.textContent);
    const tip = document.createElement("div");
    tip.className = "tip";
    tip.hidden = true;
    document.body.append(tip);
    const seat = (e) => e.target.closest?.("[data-i]");
    let lit = "";
    addEventListener("pointermove", (e) => {
      const id = seat(e)?.dataset.i ?? "";
      if (id !== lit) {
        document.querySelectorAll(".on[data-i]").forEach((d) => d.classList.remove("on"));
        if (id) document.querySelectorAll(`[data-i="${CSS.escape(id)}"]`).forEach((d) => d.classList.add("on"));
        lit = id;
      }
      tip.hidden = !who[id];
      if (tip.hidden) return;
      tip.textContent = who[id][0];
      const below = e.clientY + 18 + tip.offsetHeight < innerHeight;
      const x = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8);
      tip.style.transform = `translate(${x}px, ${below ? e.clientY + 18 : e.clientY - tip.offsetHeight - 12}px)`;
    });
    addEventListener("click", (e) => {
      const url = who[seat(e)?.dataset.i]?.[1];
      if (url) open(url, "_blank", "noopener");
    });
  }

  const openTarget = () => {
    const target = document.getElementById(decodeURIComponent(location.hash.slice(1)));
    const box = target?.closest("details");
    if (!box || box.open) return;
    box.open = true;
    target.scrollIntoView();
  };
  addEventListener("hashchange", openTarget);
  openTarget();
})();
