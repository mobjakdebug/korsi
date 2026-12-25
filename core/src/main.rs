mod profile;
mod store;

use std::{env, io, process::ExitCode};
use store::Store;

type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;

fn run() -> Result<()> {
    let args: Vec<_> = env::args().skip(1).collect();
    let words: Vec<_> = args.iter().map(String::as_str).collect();
    match words.as_slice() {
        ["profile", "list"] => {
            for layout in profile::catalog()["layouts"].as_array().unwrap() {
                println!("{}", layout["id"].as_str().unwrap());
            }
        }
        ["profile", "export"] => println!("{}", Store::user()?.export()?),
        ["profile", "validate"] => {
            profile::decode(io::stdin().lock())?;
        }
        ["profile", "import"] => Store::user()?.save(&profile::decode(io::stdin().lock())?)?,
        ["profile", "save", json] => Store::user()?.save(&profile::decode(json.as_bytes())?)?,
        ["profile", "restore"] => Store::user()?.restore()?,
        ["profile", "apply", name] => Store::user()?.apply(name)?,
        ["doctor"] => {
            let store = Store::user()?;
            let profile = store.export()?;
            profile::validate(&profile)?;
            println!("Preview profile: valid (schema {})", profile["version"]);
            println!("Config directory: {}", store.0.display());
        }
        ["--version"] => println!("korsi-core {}", env!("CARGO_PKG_VERSION")),
        _ => {
            return Err(
                "usage: korsi profile list|export|validate|import|restore|apply NAME".into(),
            );
        }
    }
    Ok(())
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(e) => {
            eprintln!("korsi: {e}");
            ExitCode::FAILURE
        }
    }
}
