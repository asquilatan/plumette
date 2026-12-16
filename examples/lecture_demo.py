"""Runnable showcase demonstrating Plumette's core lecture-slide layouts."""

from pathlib import Path

from plumette import Deck, Slide, Svg

ORM_DIAGRAM = Svg(
    """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 380 150">
  <rect x="10" y="35" width="115" height="72" rx="10" fill="#FDE2E4" stroke="#333" stroke-width="2"/>
  <text x="67" y="76" text-anchor="middle" font-family="Calibri, sans-serif" font-size="14" font-weight="bold">Java Object</text>
  <rect x="155" y="20" width="70" height="102" rx="6" fill="#D8E8F8" stroke="#333" stroke-width="2"/>
  <text x="190" y="76" text-anchor="middle" font-family="Calibri, sans-serif" font-size="15" font-weight="bold">ORM</text>
  <rect x="255" y="35" width="115" height="72" rx="10" fill="#FDE2E4" stroke="#333" stroke-width="2"/>
  <text x="312" y="76" text-anchor="middle" font-family="Calibri, sans-serif" font-size="14" font-weight="bold">Database</text>
  <line x1="125" y1="71" x2="155" y2="71" stroke="#333" stroke-width="2"/>
  <line x1="225" y1="71" x2="255" y2="71" stroke="#333" stroke-width="2"/>
</svg>"""
)


def build_demo_deck() -> Deck:
    deck = Deck(
        aspect="16:9",
        font="Calibri",
        background="#FFFFFF",
        footer="CS101 · Persistence Programming",
        slide_numbers=True,
        number_format="{current} / {total}",
    )

    deck.add_cover("Persistence Programming", subtitle="JDBC & Java Persistence API")

    # 1. Nested bullets with inline rich text & math
    s1 = Slide("JPA Entity Relationships")
    s1.bullets(
        [
            (
                "**One-to-one**",
                [
                    (
                        "Maps one entity instance to a single target via **@OneToOne** "
                        "with *cascading* and __lifecycle__ sync."
                    )
                ],
            ),
            (
                "**One-to-many**",
                [
                    (
                        "Parent holds a collection via **@OneToMany**; indexed joins run in "
                        "$O(n \\log n)$ with ==batch fetching==."
                    )
                ],
            ),
            (
                "**Many-to-many**",
                [
                    "Uses a join table with `javax.persistence` annotations and ***composite keys***."
                ],
            ),
        ]
    )
    deck.add(s1)

    # 2. 30/70 horizontal split: 6-step numbered list + highlighted code
    s2 = Slide("Steps to persist an entity object.")
    left, right = s2.split(30)
    left.numbered(
        [
            "Create an `EntityManagerFactory` object.",
            "Create an `EntityManager` object.",
            "Start a transaction.",
            "Create an entity object.",
            "Persist the entity.",
            "Commit the transaction.",
        ]
    )
    right.code(
        """import javax.persistence.*;

public class PersistExample {
    public static void main(String[] args) {
        EntityManagerFactory emf =
            Persistence.createEntityManagerFactory("Student_details");
        EntityManager em = emf.createEntityManager();
        em.getTransaction().begin();

        StudentEntity s1 = new StudentEntity(101, "Gaurav", 24);
        em.persist(s1);
        em.getTransaction().commit();
        emf.close();
        em.close();
    }
}""",
        lang="java",
        highlight_lines=[5, 6, 7, 11],
    )
    deck.add(s2)

    # 3. Stacked paragraph + vector SVG diagram + callout
    s3 = deck.add_slide("Object-Relational Mapping (ORM)")
    s3.paragraph(
        "ORM converts data between incompatible type systems in object-oriented "
        "programming languages and relational databases."
    )
    s3.svg(ORM_DIAGRAM, caption="Figure 1: Object-to-table mapping layer", max_height=2.4)
    s3.callout(
        "Containers flow vertically so paragraphs, diagrams, and callouts never overlap.",
        title="Key Takeaway",
    )

    # 4. Table + Display LaTeX math
    s4 = deck.add_slide("Complexity & Throughput")
    s4.table(
        headers=["Operation", "Time", "Notes"],
        rows=[
            ["Primary-key lookup", r"$O(\log n)$", "**B-tree** *index* scan"],
            ["Batch insert", r"$O(k)$", "==Amortized== WAL append"],
            ["Full table scan", r"$O(n)$", "Sequential page read"],
        ],
        col_widths=[30, 20, 50],
        align=["left", "center", "left"],
    )
    s4.math(
        r"\text{Throughput} = \frac{N}{T_{\text{commit}}} \le \sum_{i=1}^{k} \frac{B_i}{L_i}",
        caption="Effective transaction throughput bound",
    )

    # 5. Before / After comparison (titleless)
    s5 = deck.add_slide()
    before, after = s5.compare(arrow=True)
    before.heading("Plain POJO")
    before.code(
        "public class Person {\n    private int id;\n    private String name;\n}",
        lang="java",
    )
    after.heading("JPA Entity")
    after.code(
        "import javax.persistence.*;\n\n@Entity\npublic class Person {\n    @Id\n    private int id;\n    private String name;\n    public Person() {}\n}",
        lang="java",
        highlight_lines=[1, 3, 5, 8],
    )

    return deck


if __name__ == "__main__":
    demo = build_demo_deck()
    issues = demo.check(layout=True)
    for issue in issues:
        print(f"[slide {issue.slide_index}] {issue.severity.upper()} ({issue.code}): {issue.message}")
    out_path = demo.export_pdf(Path(__file__).with_name("lecture_demo.pdf"))
    print(f"Exported {len(demo.slides)} slides -> {out_path}")
