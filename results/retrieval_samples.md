# Sample questions and the context returned by the vector DB

Top-4 chunks per question from Chroma (cosine distance: lower = more similar).

## How do I add a page to the navigation?

**1. `docs/user-guide/writing-your-docs.md` — Writing your docs > File layout > Configure Pages and Navigation** (distance 0.2857)

````text
Writing your docs > File layout > Configure Pages and Navigation

The nav configuration setting in your `mkdocs.yml` file
defines which pages are included in the global site navigation menu as well as
the structure of that menu. If not provided, the navigation will be
automatically created by discovering all the Markdown files in the
documentation directory. An automatically created
navigation configuration will always be sorted alphanumerically by file name
(except that index files will always be listed first within a sub-section). You
will need to manually define your navigation configuratio …
````

**2. `docs/user-guide/configuration.md` — Configuration > Documentation layout > nav** (distance 0.3063)

````text
Configuration > Documentation layout > nav

This setting is used to determine the format and layout of the global navigation
for the site. A minimal navigation configuration could look like this:

```yaml
nav:
  - 'index.md'
  - 'about.md'
```

All paths in the navigation configuration must be relative to the
`docs_dir` configuration option. See the section on configuring
pages and navigation for a more detailed breakdown, including how to create
sub-sections.

Navigation items may also include links to external sites. While titles are
optional for internal links, they are required for externa …
````

**3. `docs/user-guide/writing-your-docs.md` — Writing your docs > File layout > Configure Pages and Navigation** (distance 0.3088)

````text
Writing your docs > File layout > Configure Pages and Navigation

With the above configuration we have three top level items: "Home", "User Guide"
and "About." "Home" is a link to the homepage for the site. Under the "User
Guide" section two pages are listed: "Writing your docs" and "Styling your
docs." Under the "About" section two more pages are listed: "License" and
"Release Notes."

Note that a section cannot have a page assigned to it. Sections are only
containers for child pages and sub-sections. You may nest sections as deeply as
you like. However, be careful that you don't make it too …
````

**4. `docs/user-guide/configuration.md` — Configuration > Documentation layout > not_in_nav** (distance 0.356)

````text
Configuration > Documentation layout > not_in_nav

NEW: **New in version 1.5.**

NEW: **New in version 1.6:**

If the `nav` config is not specified at all, pages specified in this config will now be excluded from the inferred navigation.

If you want to include some docs into the site but intentionally exclude them from the nav, normally MkDocs warns about this.

Adding such patterns of files (relative to `docs_dir`) into the `not_in_nav` config will prevent such warnings.

Example:

```yaml
nav:
  - Foo: foo.md
  - Bar: bar.md

not_in_nav: |
  /private.md
```

As the previous option, this fol …
````

## Give me the `copyright` line for my mkdocs.yml with the current year.

**1. `docs/user-guide/configuration.md` — Configuration > Project information > copyright** (distance 0.2752)

````text
Configuration > Project information > copyright

Set the copyright information to be included in the documentation by the theme.

**default**: `null`
````

**2. `docs/user-guide/configuration.md` — Configuration > Special YAML tags > Paths relative to the current file or site** (distance 0.3263)

````text
Configuration > Special YAML tags > Paths relative to the current file or site

NEW: **New in version 1.5.**

Some Markdown extensions can benefit from knowing the path of the Markdown file that's currently being processed, or just the root path of the current site. For that, the special tag `!relative` can be used in most contexts within the config file, though the only known usecases are within `markdown_extensions`.

Examples of the possible values are:

```yaml
- !relative  # Relative to the directory of the current Markdown file
- !relative $docs_dir  # Path of the docs_dir
- !relative $c …
````

**3. `docs/user-guide/configuration.md` — Configuration > Configuration Inheritance** (distance 0.3364)

````text
Configuration > Configuration Inheritance

Generally, a single file would hold the entire configuration for a site.
However, some organizations may maintain multiple sites which all share a common
configuration across them. Rather than maintaining separate configurations for
each, the common configuration options can be defined in a parent configuration
file which each site's primary configuration file inherits.

To define the parent for a configuration file, set the `INHERIT` (all caps) key
to the path of the parent file. The path must be relative to the location of the
primary file.

For con …
````

**4. `docs/user-guide/choosing-your-theme.md` — Choosing your Theme** (distance 0.3388)

````text
Choosing your Theme

Selecting and configuring a theme.

MkDocs includes two built-in themes (mkdocs and
readthedocs), as documented below. However, many third party
themes are available to choose from as well.

To choose a theme, set the theme configuration option in your `mkdocs.yml`
config file.

```yaml
theme:
  name: readthedocs
```
````

## How do I deploy my documentation to GitHub Pages?

**1. `docs/user-guide/deploying-your-docs.md` — Deploying your docs > GitHub Pages > Project Pages** (distance 0.2093)

````text
Deploying your docs > GitHub Pages > Project Pages

Project Pages sites are simpler as the site files get deployed to a branch
within the project repository (`gh-pages` by default). After you `checkout` the
primary working branch (usually `master`) of the git repository where you
maintain the source documentation for your project, run the following command:

```sh
mkdocs gh-deploy
```

That's it! Behind the scenes, MkDocs will build your docs and use the
ghp-import tool to commit them to the `gh-pages` branch and push the
`gh-pages` branch to GitHub.

Use `mkdocs gh-deploy --help` to get a ful …
````

**2. `docs/user-guide/deploying-your-docs.md` — Deploying your docs > GitHub Pages** (distance 0.2226)

````text
Deploying your docs > GitHub Pages

If you host the source code for a project on GitHub, you can easily use
GitHub Pages to host the documentation for your project. There are two basic

Pages sites. They are nearly identical but have some important differences,
which require a different work flow when deploying.
````

**3. `docs/user-guide/deploying-your-docs.md` — Deploying your docs > GitHub Pages > Organization and User Pages** (distance 0.2442)

````text
Deploying your docs > GitHub Pages > Organization and User Pages

User and Organization Pages sites are not tied to a specific project, and the
site files are deployed to the `master` branch in a dedicated repository named
with the GitHub account name. Therefore, you need working copies of two
repositories on our local system. For example, consider the following file
structure:

```text
my-project/
    mkdocs.yml
    docs/
orgname.github.io/
```

After making and verifying updates to your project you need to change
directories to the `orgname.github.io` repository and call the
`mkdocs gh-deplo …
````

**4. `docs/user-guide/deploying-your-docs.md` — Deploying your docs > GitHub Pages > Custom Domains** (distance 0.265)

````text
Deploying your docs > GitHub Pages > Custom Domains

GitHub Pages includes support for using a Custom Domain for your site. In
addition to the steps documented by GitHub, you need to take one additional step
so that MkDocs will work with your custom domain. You need to add a `CNAME` file
to the root of your docs_dir. The file must contain a single bare domain or
subdomain on a single line (see MkDocs' own CNAME file as an example). You may
create the file manually, or use GitHub's web interface to set up the custom
domain (under Settings / Custom Domain). If you use the web interface, GitHub
w …
````

## How can I switch my site to the readthedocs theme?

**1. `docs/user-guide/choosing-your-theme.md` — Choosing your Theme > readthedocs** (distance 0.2417)

````text
Choosing your Theme > readthedocs

A clone of the default theme used by the Read the Docs service, which offers
the same restricted feature set as its parent theme. Like its parent theme, only
two levels of navigation are supported.

ReadTheDocs

In addition to the default theme configuration options, the `readthedocs`
theme supports the following options:

*   **`highlightjs`**: Enables highlighting of source code in code blocks using
    the highlight.js JavaScript library. Default: `True`.

*   **`hljs_languages`**: By default, highlight.js only supports 23 common
    languages. List additi …
````

**2. `docs/user-guide/choosing-your-theme.md` — Choosing your Theme** (distance 0.2586)

````text
Choosing your Theme

Selecting and configuring a theme.

MkDocs includes two built-in themes (mkdocs and
readthedocs), as documented below. However, many third party
themes are available to choose from as well.

To choose a theme, set the theme configuration option in your `mkdocs.yml`
config file.

```yaml
theme:
  name: readthedocs
```
````

**3. `docs/user-guide/choosing-your-theme.md` — Choosing your Theme > readthedocs** (distance 0.2923)

````text
Choosing your Theme > readthedocs

*   **`locale`**: The locale (language/location) used to
    build the theme. If your locale is not yet supported, it will fall back
    to the default.

    The following locales are supported by this theme:

    * `en`: English (default)
    * (see the list of existing directories `mkdocs/themes/readthedocs/locales/*/`)

    See the guide on localizing your theme for more information.

*   **`logo`**: To set a logo on your project instead of the plain text
    `site_name`, set this variable to be the location of your image. Default: `null`.
````

**4. `docs/user-guide/deploying-your-docs.md` — Deploying your docs > Read the Docs** (distance 0.3036)

````text
Deploying your docs > Read the Docs

Read the Docs offers free documentation hosting. You can import your docs
using the Git version control system. Read the Docs supports MkDocs out-of-the-box.
Follow the instructions on their site to arrange the files in your repository properly,
create an account and point it at your publicly hosted repository. If properly
configured, your documentation will update each time you push commits to your
public repository.
````
