package standards;

import com.tngtech.archunit.core.importer.ClassFileImporter;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import static com.tngtech.archunit.lang.syntax.ArchRuleDefinition.noClasses;

class ArchitectureTest {
    @Test void boundaries() {
        var classes = new ClassFileImporter().importPath(Path.of("target/classes"));
        noClasses().that().resideInAPackage("..domain..").should()
            .dependOnClassesThat().resideInAnyPackage("..application..", "..adapters..", "org.springframework..")
            .allowEmptyShould(true).check(classes);
        noClasses().that().resideInAPackage("..application..").should()
            .dependOnClassesThat().resideInAPackage("..adapters..")
            .allowEmptyShould(true).check(classes);
    }
}
