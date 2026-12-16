<<<<<<< core
R-006-19: New code follows the Code Layout Standard (.workspace/framework/docs/code-layout.md): place feature code in its module folder with layered files (controller/service/repository/dto/types/test for backend; features/<feature> with components/hooks/api for frontend); put cross-cutting code in core/ or shared/. Match the existing repo layout when it already differs; do not scatter a feature across unrelated layers.
=======
R-006-19: New code follows the component's existing folder layout, naming, and layering as recorded in .workspace/knowledge/conventions.md: put it beside the code it resembles. The Code Layout Standard (.workspace/framework/docs/code-layout.md) applies only to a new component with no precedent in the project. Never move or re-layer working code to match the standard, and do not scatter a feature across unrelated layers.
>>>>>>> pack
